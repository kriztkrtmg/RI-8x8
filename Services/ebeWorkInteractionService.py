import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from Config.ebe_config import RI_EightByEight_Config
from util.config import logger
from Services.ebeWorkTokenService import EBEWorkTokenServiceClass


class EBEWorkInteractionServiceClass:

    def __init__(self, start_date, end_date, sf_conn):
        self.start_date = start_date
        self.end_date = end_date
        self.sf_conn = sf_conn
        self.endPoint = f"{RI_EightByEight_Config.BASE_URL}/{RI_EightByEight_Config.WORK_ANALYTICS_ENDPOINT}"

    def get_duration(self, talk_time):
        """
        Convert talk time to formatted duration string
        Handles both seconds (int) and time format (HH:MM:SS)
        """
        if not talk_time:
            return "", 0

        # Handle time format (HH:MM:SS)
        if isinstance(talk_time, str) and ":" in talk_time:
            try:
                time_parts = talk_time.split(":")
                if len(time_parts) == 3:
                    hours = int(time_parts[0])
                    minutes = int(time_parts[1])
                    seconds = int(time_parts[2])
                    duration_seconds = hours * 3600 + minutes * 60 + seconds
                else:
                    duration_seconds = 0
            except (ValueError, IndexError):
                duration_seconds = 0
        else:
            # Handle seconds format
            try:
                duration_seconds = int(talk_time)
            except (ValueError, TypeError):
                duration_seconds = 0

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

    def process_direction_dependent_fields(self, record):
        """
        Process fields that depend on call direction (incoming/outgoing)
        """
        direction = str(record.get("direction", "")).lower()

        # Set media type to Phone for Work API
        record["mediaType"] = "Phone"

        # Process agent names and channel info based on direction
        if direction == "incoming":
            record["agentNames"] = record.get("calleeName", "")
            record["channelId"] = record.get("callee", "")
            record["channelName"] = record.get("calleeName", "")
            record["customerName"] = record.get("callerName", "")
            record["customerNumber"] = record.get("caller", "")[-10:]
        elif direction == "outgoing" or direction == "internal":
            record["agentNames"] = record.get("callerName", "")
            record["channelId"] = record.get("caller", "")
            record["channelName"] = record.get("callerName", "")
            record["customerName"] = record.get("calleeName", "")
            record["customerNumber"] = record.get("callee", "")[-10:]
        else:
            # Default to incoming logic if direction is unclear
            record["agentNames"] = record.get("calleeName", "")
            record["channelId"] = record.get("callee", "")
            record["channelName"] = record.get("calleeName", "")
            record["customerName"] = record.get("callerName", "")
            record["customerNumber"] = record.get("caller", "")[-10:]

    def process_outcome(self, record):
        """
        Process outcome based on answered/abandoned/missed flags
        """
        if record.get("missed") and record.get("missed") != "-":
            record["outcome"] = "Missed"
        elif record.get("abandoned") and record.get("abandoned") != "-":
            record["outcome"] = "Abandoned"
        elif record.get("answered") and record.get("answered") != "-":
            record["outcome"] = "Answered"
        else:
            record["outcome"] = "Unknown"

    def calculate_missing_fields(self, record):
        """
        Calculate missing fields to match Contact Center data structure
        """
        # Call_Recording_Link__c - Set to empty string
        record["callRecordingLink"] = ""

    def parse_value_to_datetime(self, value):
        """
        Parse datetime string to datetime object
        """
        try:
            if not value:
                return None
            # Handle different datetime formats
            if "T" in str(value):
                date_time_str = str(value)[:19].replace("T", " ")
            else:
                date_time_str = str(value)[:19]

            dt_final = datetime.strptime(date_time_str, "%Y-%m-%d %H:%M:%S")
            # Localize to America/New_York
            dt_final = dt_final.replace(
                tzinfo=ZoneInfo(RI_EightByEight_Config.TIME_ZONE)
            )
            # Convert to UTC for consistency with Contact Center data
            dt_final = dt_final.astimezone(ZoneInfo("UTC"))
            # Remove timezone info for consistency
            dt_final = dt_final.replace(tzinfo=None)
            return dt_final
        except Exception as e:
            logger.warning(f"Error parsing datetime {value}: {e}")
            return None

    def filter_record_data_list(self, record_data_list):
        """
        Filter out records that are already present in Call_Log__c object.
        Similar to Contact Center implementation but uses callId field for Work API.
        """
        new_record_df = pd.DataFrame(record_data_list)
        query_str = "SELECT Id, Interaction_Id__c from Call_Log__c"
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] != 0:
            existing_record_df = pd.DataFrame(query_response["records"]).drop(
                columns=["attributes"]
            )
            # For Work API, we use callId as the interaction identifier
            new_record_df = new_record_df[
                ~new_record_df["callId"].isin(existing_record_df["Interaction_Id__c"])
            ]
        return new_record_df.to_dict("records")

    def process_work_interaction_details(self, response_data):
        """
        Process Work API interaction details
        """
        record_data_list = []

        for interaction in response_data:
            record = {}

            # Process basic fields
            for field in RI_EightByEight_Config.WORK_INTERACTION_METRICS:
                if field in interaction:
                    record[field] = interaction[field]

            # Filter out records where direction is outbound and SIP ID doesn't contain '@'
            direction = str(record.get("direction", "")).lower()
            sip_call_id = str(record.get("sipCallId", ""))
            
            if direction == "outgoing" and "@" not in sip_call_id:
                logger.info(f"Skipping outbound record with SIP ID '{sip_call_id}' (no @ symbol)")
                continue

            # Process direction-dependent fields
            self.process_direction_dependent_fields(record)

            # Process outcome
            self.process_outcome(record)

            # Process duration
            talk_time = record.get("talkTime")
            if talk_time:
                duration_str, duration_seconds = self.get_duration(talk_time)
                record["duration"] = duration_str
                record["durationInSeconds"] = duration_seconds
            else:
                record["duration"] = ""
                record["durationInSeconds"] = 0

            # Process timestamps
            start_time = record.get("startTime")
            if start_time:
                record["startTime"] = self.parse_value_to_datetime(start_time)

            disconnected_time = record.get("disconnectedTime")
            if disconnected_time:
                record["disconnectedTime"] = self.parse_value_to_datetime(
                    disconnected_time
                )

            # Set source identifier
            record["source"] = "8x8 Work"

            # Calculate missing fields to match Contact Center structure
            self.calculate_missing_fields(record)

            record_data_list.append(record)

        # Filter out records that are already present in Call_Log__c object
        if record_data_list:
            filtered_record_data_list = self.filter_record_data_list(record_data_list)
            return filtered_record_data_list
        return record_data_list

    def get_work_interaction_details(self, endpoint):
        """
        Fetch interaction details from Work API
        """
        work_token_class = EBEWorkTokenServiceClass()
        access_token = work_token_class.get_work_token()

        headers = {
            "Authorization": f"Bearer {access_token}",
            "8x8-apikey": work_token_class.api_key,
            "Content-Type": "application/json",
        }

        response = requests.get(endpoint, headers=headers)
        return response

    def get_work_interaction_details_main(self):
        """
        Main method to get Work API interaction details
        """
        all_data = []

        try:
            # Format dates for Work API
            start_time_str = self.start_date.strftime("%Y-%m-%d %H:%M:%S")
            end_time_str = self.end_date.strftime("%Y-%m-%d %H:%M:%S")

            # Build endpoint with parameters
            endpoint = (
                f"{self.endPoint}?"
                f"pbxId={RI_EightByEight_Config.WORK_PBX_ID}&"
                f"startTime={start_time_str}&"
                f"endTime={end_time_str}&"
                f"timeZone={RI_EightByEight_Config.TIME_ZONE}&"
                f"pageSize=5000"
            )

            logger.info(f"Fetching Work API interaction details from: {endpoint}")

            response = self.get_work_interaction_details(endpoint)

            # Debug: Log the actual response
            logger.info(f"Work API response status: {response.status_code}")
            logger.info(
                f"Work API response content: {response.text[:1000]}..."
            )  # First 1000 chars

            if response.status_code != 200:
                raise Exception(
                    f"Failed to fetch Work API Interaction Details. Status: {response.status_code} - {response.text}"
                )

            response_data = response.json()

            # Extract the data array from the response
            if response_data and "data" in response_data:
                data_array = response_data["data"]
                logger.info(f"Retrieved {len(data_array)} Work API interaction records")
                all_data.extend(data_array)
            else:
                logger.warning("No data field found in Work API response")
                logger.info(
                    f"Response structure: {list(response_data.keys()) if response_data else 'Empty response'}"
                )

            if all_data:
                processed_data = self.process_work_interaction_details(all_data)
                logger.info(
                    f"Processed {len(processed_data)} Work API interaction records"
                )
                return processed_data
            else:
                logger.info("No Work API interaction data found")
                return []

        except Exception as e:
            logger.error(f"Error fetching Work API interaction details: {str(e)}")
            raise e
