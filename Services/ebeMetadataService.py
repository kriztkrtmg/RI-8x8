import re
import pandas as pd
from util.config import logger
from Config.ebe_config import RI_EightByEight_Config


class EBEMetadataServiceClass:

    def __init__(self, sf_conn):
        self.sf_conn = sf_conn

    def mergeDetails(self, interation_details, survey_details):
        interaction_df = pd.DataFrame(interation_details)
        if not survey_details:
            return interaction_df

        survey_df = pd.DataFrame(survey_details)
        merged_df = pd.merge(interaction_df, survey_df, on="interactionId", how="left")
        return merged_df

    def processCustomerNumber(self, numberStr):
        if pd.isna(numberStr) or numberStr.strip() == "":
            return None

        # Clean the number to remove leading country codes
        if numberStr.startswith("+1"):
            numberStr = numberStr[2:]
        elif numberStr.startswith("1") and len(numberStr) == 11:
            numberStr = numberStr[1:]

        # Ensure the result is 10 digits and valid
        if (len(numberStr) == 10 or len(numberStr) == 4) and re.match("^\\d+$", numberStr): # 4 digit for Internal Call Extension Lines
            return numberStr
        else:
            return None  # Invalid number

    def transformDetails(self, mergedRecords):
        string_cols = [
            "agentNotes",
            "accountId",
            "callPurpose",
            "channelId",
            "channelName",
            "customerName",
            "customerNumber",
            "duration",
            "direction",
            "participantHandlingDuration",
            "interactionId",
            "interactionType",
            "mediaType",
            "outboundPhoneCode",
            "outcome",
            "participantName",
            "participantOfferAction",
            "policyId",
            "queueName",
            "recordingLink",
            "taskId",
            "transactionId",
            "wrapUpCodeText",
        ]
        integer_cols = ["results", "durationInSeconds"]
        datetime_cols = ["creationTime", "finishedTime"]

        df_cols = mergedRecords.columns
        existing_str_columns = [col for col in string_cols if col in df_cols]
        mergedRecords[existing_str_columns] = mergedRecords[
            existing_str_columns
        ].astype(str)
        mergedRecords[existing_str_columns] = mergedRecords[
            existing_str_columns
        ].replace("nan", None)

        existing_integer_columns = [col for col in integer_cols if col in df_cols]
        mergedRecords[existing_integer_columns] = (
            mergedRecords[existing_integer_columns].fillna(0).astype(int)
        )
        mergedRecords[existing_integer_columns] = mergedRecords[
            existing_integer_columns
        ].replace(0, None)

        existing_datetime_columns = [col for col in datetime_cols if col in df_cols]
        mergedRecords[existing_datetime_columns] = mergedRecords[
            existing_datetime_columns
        ].apply(pd.to_datetime, errors="coerce")
        mergedRecords[existing_datetime_columns] = mergedRecords[
            existing_datetime_columns
        ].apply(lambda x: x.dt.strftime("%Y-%m-%dT%H:%M:%S"))

        direction_map = {"InboundDir": "In Bound", "OutboundDir": "Out Bound"}
        if "direction" in mergedRecords.columns:
            mergedRecords["direction"] = mergedRecords["direction"].map(direction_map)

        if "customerNumber" in mergedRecords.columns:
            mergedRecords["customerNumber"] = mergedRecords["customerNumber"].apply(
                self.processCustomerNumber
            )

        mergedRecords.replace(
            to_replace=[None, "nan", "None", "null", "N/A", "NA"],
            value=pd.NA,
            inplace=True,
        )

        # Map needed columns
        required_keys = [
            col for col in df_cols if col in RI_EightByEight_Config.KEY_MAPPING.keys()
        ]
        filtered_df = mergedRecords[required_keys].rename(
            columns=RI_EightByEight_Config.KEY_MAPPING
        )
        return filtered_df

    def transformWorkDetails(self, mergedRecords):
        """
        Transform Work API details using Work-specific field mappings
        """
        string_cols = [
            "channelId",  # Mapped to Channel_Id__c
            "channelName",  # Mapped to Channel_Name__c
            "customerName",  # Mapped to Customer_Name__c
            "customerNumber",  # Mapped to Customer_Number__c
            "direction",  # Mapped to Direction__c
            "outcome",  # Mapped to Outcome__c
            "source",  # Mapped to Source__c
            "mediaType",  # Mapped to Media_Type__c
            "agentNames",  # Mapped to Agent_Names__c
            "duration",  # Mapped to Duration__c
            "sipCallId",  # Mapped to SIP_Call_Id__c
            "callRecordingLink",  # Mapped to Call_Recording_Link__c
        ]
        integer_cols = ["results", "durationInSeconds"]
        datetime_cols = ["startTime", "disconnectedTime"]

        df_cols = mergedRecords.columns
        existing_str_columns = [col for col in string_cols if col in df_cols]
        mergedRecords[existing_str_columns] = mergedRecords[
            existing_str_columns
        ].astype(str)
        mergedRecords[existing_str_columns] = mergedRecords[
            existing_str_columns
        ].replace("nan", None)

        existing_integer_columns = [col for col in integer_cols if col in df_cols]
        mergedRecords[existing_integer_columns] = (
            mergedRecords[existing_integer_columns].fillna(0).astype(int)
        )
        mergedRecords[existing_integer_columns] = mergedRecords[
            existing_integer_columns
        ].replace(0, None)

        existing_datetime_columns = [col for col in datetime_cols if col in df_cols]
        mergedRecords[existing_datetime_columns] = mergedRecords[
            existing_datetime_columns
        ].apply(pd.to_datetime, errors="coerce")
        mergedRecords[existing_datetime_columns] = mergedRecords[
            existing_datetime_columns
        ].apply(lambda x: x.dt.strftime("%Y-%m-%dT%H:%M:%S"))

        # Add this missing direction mapping for Work API
        direction_map = {
            "Incoming": "In Bound",
            "Outgoing": "Out Bound",
            "Internal": "Internal",
        }
        if "direction" in mergedRecords.columns:
            mergedRecords["direction"] = mergedRecords["direction"].map(direction_map)

        if "customerNumber" in mergedRecords.columns:
            mergedRecords["customerNumber"] = mergedRecords["customerNumber"].apply(
                self.processCustomerNumber
            )

        mergedRecords.replace(
            to_replace=[None, "nan", "None", "null", "N/A", "NA"],
            value=pd.NA,
            inplace=True,
        )

        # Map needed columns using Work API mapping
        required_keys = [
            col
            for col in df_cols
            if col in RI_EightByEight_Config.WORK_KEY_MAPPING.keys()
        ]
        filtered_df = mergedRecords[required_keys].rename(
            columns=RI_EightByEight_Config.WORK_KEY_MAPPING
        )
        return filtered_df

    def appendAccountContact(self, record_df):
        phone_numbers = tuple(record_df["Customer_Number__c"].dropna().unique())
        phone_numbers_str = ",".join([f"'{phone}'" for phone in phone_numbers])
        # Get Salesforce Contacts
        query_str = f"SELECT Id, Normalized_Phone_Number__c, AccountId FROM Contact WHERE Normalized_Phone_Number__c IN ({phone_numbers_str})"
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] == 0:
            return record_df
        temp_df = pd.DataFrame(query_response["records"]).drop(columns=["attributes"])
        temp_df = temp_df.rename(
            columns={
                "Id": "Contact__c",
                "AccountId": "Account__c",
                "Normalized_Phone_Number__c": "Customer_Number__c",
            }
        )
        merged_df = pd.merge(record_df, temp_df, on="Customer_Number__c", how="left")
        merged_df = merged_df.drop_duplicates()
        return merged_df

    def insert_metadata(self, record_df):
        BATCH_SIZE = 500
        list_of_records = [
            {k: v for k, v in record.items() if not pd.isna(v)}
            for record in record_df.to_dict(orient="records")
        ]
        logger.info(
            f"Number of Call_Logs__c records to insert : {len(list_of_records)}"
        )
        created_ids = []
        error_msgs = []
        for i in range(0, len(list_of_records), BATCH_SIZE):
            batch_records = list_of_records[i : i + BATCH_SIZE]
            logger.info(
                f"Processing Batch {i//BATCH_SIZE + 1} - Records {i+1} to {min(i+BATCH_SIZE, len(list_of_records))}"
            )
            response = self.sf_conn.bulk.Call_Log__c.insert(batch_records)
            if response:
                for item in response:
                    if item.get("success"):
                        created_ids.append(item["id"])
                        error_msgs.append(None)
                    else:
                        created_ids.append(None)
                        error_msgs.append(item.get("errors"))
                        logger.info(f"Failed to insert data : {item.get('errors')}")

        record_df["Call_Id"] = created_ids
        record_df["Insert_Error_Message"] = error_msgs
        logger.info(
            f"Total Call_Logs__c records inserted : {len(record_df['Call_Id'].dropna().unique())}"
        )
        return record_df

    def update_metadata(self, record_df):
        BATCH_SIZE = 500
        list_of_records = [
            {k: v for k, v in record.items() if not pd.isna(v)}
            for record in record_df.to_dict(orient="records")
        ]
        logger.info(
            f"Number of Call_Logs__c records to update : {len(list_of_records)}"
        )
        updated_ids = []
        error_msgs = []
        for i in range(0, len(list_of_records), BATCH_SIZE):
            batch_records = list_of_records[i : i + BATCH_SIZE]
            logger.info(
                f"Processing Batch {i//BATCH_SIZE + 1} - Records {i+1} to {min(i+BATCH_SIZE, len(list_of_records))}"
            )
            response = self.sf_conn.bulk.Call_Log__c.update(batch_records)
            if response:
                for item in response:
                    if item.get("success"):
                        updated_ids.append(item["id"])
                        error_msgs.append(None)
                    else:
                        updated_ids.append(None)
                        error_msgs.append(item.get("errors"))

        logger.info(f"Total Call_Logs__c records updated : {len(updated_ids)}")
        return record_df

    def attach_survey(self, survey_df):
        query_str = (
            "SELECT Id, Interaction_Id__c from Call_Log__c WHERE CSAT_Score__c = null"
        )
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] == 0:
            return pd.DataFrame()
        sf_record_df = pd.DataFrame(query_response["records"]).drop(
            columns=["attributes"]
        )
        sf_record_df = sf_record_df[
            sf_record_df["Interaction_Id__c"].isin(survey_df["Interaction_Id__c"])
        ]
        if sf_record_df.empty:
            return pd.DataFrame()
        merged_df = pd.merge(
            sf_record_df, survey_df, on="Interaction_Id__c", how="left"
        )
        merged_df = merged_df.drop(columns=["Interaction_Id__c"])
        return merged_df

    def get_metadata(self, details, metaType, source="ContactCenter"):
        details_df = pd.DataFrame(details)
        if metaType == "Interaction":
            logger.info(f"Transforming {source} Interaction Details...")
            if source == "Work":
                transformed_records = self.transformWorkDetails(details_df)
            else:
                transformed_records = self.transformDetails(details_df)
            return transformed_records
        if metaType == "Survey":
            logger.info(f"Transforming Survey Details...")
            transformed_records = self.transformDetails(details_df)
            survey_df = self.attach_survey(transformed_records)
            return survey_df

        # total_records = self.appendAccountContact(transformed_records)
