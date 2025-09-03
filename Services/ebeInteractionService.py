import json
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from Config.ebe_config import RI_EightByEight_Config
from util.config import logger
from Services.ebeTokenService import EBETokenServiceClass


class EBEInteractionServiceClass:

    def __init__(self, interactionId, sf_conn):
        self.interactionId = interactionId
        self.endPoint = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.ANALYTICS_ENDPOINT}/"
            f"{self.interactionId}/"
            f"{RI_EightByEight_Config.DATA_SIZE}"
        )

        self.sf_conn = sf_conn

    def process_participants_key(self, value_list):
        unique_names = set()
        offer_actions_formatted = []
        for participant in value_list:
            participant_name = participant.get("participantName")
            participant_offer_action = participant.get("participantOfferAction")
            unique_names.add(participant_name)
            offer_actions_formatted.append(
                f"{participant_name} - {participant_offer_action}"
            )

        agent_names = ", ".join(unique_names)
        agent_offer_actions = ", ".join(offer_actions_formatted)
        return {"agentNames": agent_names, "agentOfferActions": agent_offer_actions}

    def get_duration(self, creation_date_time, finished_date_time):
        duration_seconds = (finished_date_time - creation_date_time).total_seconds()
        hours = int(duration_seconds // 3600)
        minutes = int((duration_seconds % 3600) // 60)
        seconds = int(duration_seconds % 60)

        duration_str = ""
        if hours > 0:
            duration_str += f"{hours} hour" + ("s" if hours > 1 else "") + " "
        if minutes > 0:
            duration_str += f"{minutes} minute" + ("s" if minutes > 1 else "") + " "
        if seconds > 0 or not duration_str:
            duration_str += f"{seconds} second" + ("s" if seconds > 1 else "")

        return duration_str

    def get_handling_duration(self, handling_duration):
        handling_duration = int(handling_duration)
        duration_seconds = handling_duration / 1000
        hours = int(duration_seconds // 3600)
        minutes = int((duration_seconds % 3600) // 60)
        seconds = int(duration_seconds % 60)

        duration_str = ""
        if hours > 0:
            duration_str += f"{hours} hour" + ("s" if hours > 1 else "") + " "
        if minutes > 0:
            duration_str += f"{minutes} minute" + ("s" if minutes > 1 else "") + " "
        if seconds > 0 or not duration_str:
            duration_str += f"{seconds} second" + ("s" if seconds > 1 else "")

        return duration_str, duration_seconds

    def handle_empty_direction(self, record):
        media_type = str(record.get("mediaType"))
        interaction_type = str(record.get("interactionType"))

        if media_type == "VoiceMail":
            record["direction"] = "InboundDir"
            record["customerNumber"] = record.get("origination")
        elif interaction_type == "InternalCall":
            record["direction"] = "OutboundDir"

    def handle_existing_direction(self, record):
        direction = str(record.get("direction"))
        if direction == "InboundDir" and "origination" in record:
            record["customerNumber"] = record.get("origination")
        elif direction == "OutboundDir" and "destination" in record:
            record["customerNumber"] = record.get("destination")

    def evaluate_and_modify_map(self, record):
        if "direction" not in record:
            self.handle_empty_direction(record)
        else:
            self.handle_existing_direction(record)
        return record

    def parse_value_to_datetime(self, value):
        try:
            date_time_str = value[:19].replace("T", " ")
            dt_final = datetime.strptime(date_time_str, "%Y-%m-%d %H:%M:%S")
            # Localize to America/New_York
            dt_final = dt_final.replace(tzinfo=ZoneInfo("America/New_York"))
            dt_final = dt_final.astimezone(ZoneInfo("UTC"))
            dt_final = dt_final.replace(tzinfo=None)
            return dt_final
            # return datetime.strptime(date_time_str, '%Y-%m-%d %H:%M:%S') + timedelta(hours=5)
        except Exception as e:
            try:
                date_time_str_hm = value[:16].replace("T", " ") + ":00"
                dt_final = datetime.strptime(date_time_str_hm, "%Y-%m-%d %H:%M:%S")
                # Localize to America/New_York
                dt_final = dt_final.replace(tzinfo=ZoneInfo("America/New_York"))
                dt_final = dt_final.astimezone(ZoneInfo("UTC"))
                dt_final = dt_final.replace(tzinfo=None)
                return dt_final
                # return datetime.strptime(date_time_str_hm, '%Y-%m-%d %H:%M:%S') + timedelta(hours=5)
            except Exception as fallback_exception:
                logger.warning(f"Error parsing datetime: {fallback_exception}")
                raise ValueError("Invalid date-time format") from fallback_exception

    def get_external_transaction_data(self, value: str) -> dict:
        """
        Extracts and maps specific key-value pairs from a formatted string into a dictionary.

        The input string should have the format: "[Key1|Value1][Key2|Value2]...".
        Only certain keys are extracted and renamed according to a predefined mapping.

        Args:
            value (str): The formatted input string containing transaction data.

        Returns:
            dict: A dictionary with keys: 'account_id', 'policy_id', 'task_id', and 'call_purpose'.
                The values are extracted from the string or set to None if not found or if the input is "null".
        """
        key_map = {
            "accountid": "account_id",
            "policyid": "policy_id",
            "taskid": "task_id",
            "source": "call_purpose",
        }

        data = {mapped_key: None for mapped_key in key_map.values()}

        # Remove leading/trailing brackets and split by "]["
        parts = value.strip("[]").split("][")
        for part in parts:
            if "|" not in part:
                continue
            key, val = map(str.strip, part.split("|", 1))
            mapped_key = key_map.get(key.lower())
            if mapped_key:
                data[mapped_key] = val

        return data

    def get_record_data(self, items):
        record_data = {}
        creation_date_time = None
        finished_date_time = None
        for item in items:
            key = item["key"]
            value = item.get("value")

            if isinstance(value, dict):
                value = value.get("value")

            elif isinstance(value, list):
                if key == "participants" and value:
                    participant_data = self.process_participants_key(value)
                    record_data["agentNames"] = participant_data["agentNames"]
                    record_data["agentOfferActions"] = participant_data[
                        "agentOfferActions"
                    ]
                    continue
                else:
                    value = ", ".join(map(str, value)) if value else ""

            if key == "time" and isinstance(value, str):
                continue
            if key == "participantHandlingDuration" and isinstance(value, int):
                handling_duraction, handling_duraction_seconds = (
                    self.get_handling_duration(value)
                )
                record_data[key] = handling_duraction
                record_data["durationInSeconds"] = handling_duraction_seconds
                continue
            if key == "creationTime" and isinstance(value, str):
                creation_date_time = self.parse_value_to_datetime(value)
                record_data[key] = creation_date_time
                continue
            if key == "finishedTime" and isinstance(value, str):
                finished_date_time = self.parse_value_to_datetime(value)
                record_data[key] = finished_date_time
                continue
            if key == "externalTransactionData" and isinstance(value, str):
                if value != "null":
                    ext_txn_data = self.get_external_transaction_data(value)
                    record_data["accountId"] = ext_txn_data.get("account_id")
                    record_data["policyId"] = ext_txn_data.get("policy_id")
                    record_data["taskId"] = ext_txn_data.get("task_id")
                    record_data["callPurpose"] = ext_txn_data.get("call_purpose")
                continue

            # if creation_date_time and finished_date_time:
            #     record_data['duration'] = self.get_duration(creation_date_time, finished_date_time)

            if key == "interactionId" and isinstance(value, str):
                record_data["recordingLink"] = (
                    f"{RI_EightByEight_Config.RECORDING_LINK_ENDPOINT}{value}"
                )

            if value:
                record_data[key] = value

        return self.evaluate_and_modify_map(record_data)

    def filter_record_data_list(self, record_data_list):
        # Filter out records that are already present in Call_Log__c object.
        new_record_df = pd.DataFrame(record_data_list)
        query_str = "SELECT Id, Interaction_Id__c from Call_Log__c"
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] != 0:
            existing_record_df = pd.DataFrame(query_response["records"]).drop(
                columns=["attributes"]
            )
            new_record_df = new_record_df[
                ~new_record_df["interactionId"].isin(
                    existing_record_df["Interaction_Id__c"]
                )
            ]
        return new_record_df.to_dict("records")

    def process_interaction_details(self, response_data):
        record_data_list = []
        for interaction in response_data:
            items = interaction.get("items", [])
            record_data = self.get_record_data(items)
            record_data["source"] = "8x8 Contact Center"
            record_data_list.append(record_data)
        # if record_data_list:
        #     filtered_record_data_list = self.filter_record_data_list(record_data_list)
        #     return filtered_record_data_list
        if record_data_list:
            filtered_record_data_list = self.filter_record_data_list(record_data_list)
            return filtered_record_data_list
        return record_data_list

    def get_interaction_details(self, endpoint):
        ebe_token_class = EBETokenServiceClass()
        access_token = ebe_token_class.get_ebe_token()
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        response = requests.get(endpoint, headers=headers)
        return response

    # def getInteractionDetailsAll(self):
    #     all_data = []
    #     next_endpoint = self.endPoint

    #     while next_endpoint:
    #         response = self.get_interaction_details(next_endpoint)
    #         if response.status_code != 200:
    #             raise Exception(
    #                 f"Failed to fetch Survey Details. Status: {response.status_code} - {response.text}"
    #             )
    #         try:
    #             response_data = response.json()
    #             if response_data:
    #                 all_data.extend(response_data)
    #                 last_document_id = response.headers.get('Last-Document-Id', '').rstrip("=")
    #                 if last_document_id:
    #                     next_endpoint = f"{self.endPoint}&lastDocumentId={last_document_id}"
    #                 else:
    #                     next_endpoint = None
    #         except json.JSONDecodeError as e:
    #             raise Exception(f"Deserialization failed: {str(e)}")
    #     if all_data:
    #         return self.process_interaction_details(all_data)
    #     return []

    def getInteractionDetails(self):
        response = self.get_interaction_details(self.endPoint)
        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch Survey Details. Status: {response.status_code} - {response.text}"
            )
        try:
            logger.info(f"Fetching Interaction Details...")
            response_data = response.json()
            if response_data:
                return self.process_interaction_details(response_data)
            return []
        except json.JSONDecodeError as e:
            raise Exception(f"Deserialization failed: {str(e)}")
