import time

# import numpy as np
import pandas as pd
from util.config import logger

# from concurrent.futures import ThreadPoolExecutor
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass
from Connector.salesforce_connector import SFConnectionClass
from Services.ebeContentService import EBEContentServiceClass
from Services.ebeMetadataService import EBEMetadataServiceClass


class AIServiceClass:

    def __init__(self, env, start_date, finish_date):
        self.env = env
        self.start_date = start_date
        self.finish_date = finish_date
        self.sf_conn = SFConnectionClass(env).get_connection()
        self.get_id_endpoint = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.RECORDING_OBJECT_CONTENT_ENDPOINT}"
        )
        self.token_class = EBETokenServiceClass()
        self.content_class = EBEContentServiceClass(self.env)
        self.metadata_class = EBEMetadataServiceClass(self.sf_conn)
        self.columns_needed = [
            "Id",
            "Summary__c",
            "Sentiment__c",
            "Resolution__c",
            "Call_Reason_Automated__c",
            "Transcript_Link__c",
            "Last_Stage__c",
            "Audio_File__c",
            # Call Quality Assessment Related Fields
            "Final_Score_5_Scale__c",
            "Final_Score_100_Scale__c",
            "Action_Plan__c",
            "Overall_Comments__c",
            "Call_Status__c",
            "Email_Subject__c",
            "Email_Body__c",
            "SMS_Body__c",
            "Greeting_and_Call_Opening_Score__c",
            "Greeting_and_Call_Opening_Comments__c",
            "Verification_and_Compliance_Score__c",
            "Verification_and_Compliance_Comments__c",
            "Communication_Quality_Score__c",
            "Communication_Quality_Comments__c",
            "Request_Identification_Score__c",
            "Request_Identification_Comments__c",
            "Empathy_and_Engagement_Score__c",
            "Empathy_and_Engagement_Comments__c",
            "Adherence_to_Policies_Score__c",
            "Adherence_to_Policies_Comments__c",
            "Script_Adherence_Failures__c",
            "Call_Outcome_Score__c",
            "Call_Outcome_Comments__c",
            "Additional_Opportunities_Score__c",
            "Additional_Opportunities_Comments__c",
            "Addressed_Price_and_Motivator_Score__c",
            "Addressed_Price_and_Motivator_Comments__c",
            "Risk_Review_Coverage_Evaluation_Score__c",
            "Risk_Review_Coverage_Evaluation_Comments__c",
            "RM_Decision_and_Explanation_Score__c",
            "RM_Decision_and_Explanation_Comments__c",
            "Cross_Sell_Opportunity_Score__c",
            "Cross_Sell_Opportunity_Comments__c",
            "Call_Closing_and_Next_Steps_Score__c",
            "Call_Closing_and_Next_Steps_Comments__c",
        ]

    def get_records(self):
        """
        This function fetches records from Salesforce that are not completed,
        have diarization speakers assigned, and within the given date range.

        Returns:
            DataFrame: A DataFrame containing the required records.
        """
        # query_str = f"""
        #     SELECT Id, Interaction_Id__c, Recording_Ids__c, Diarization_Speakers__c, Call_Purpose__c
        #     FROM Call_Log__c
        #     WHERE
        #         Last_Stage__c != 'Completed' AND
        #         Diarization_Speakers__c != null AND
        #         Interaction_Creation_Time__c >= {self.start_date} AND
        #         Interaction_Finished_Time__c <= {self.finish_date}
        #         ORDER BY CreatedDate LIMIT 5
        # """
        query_str = f"""
            SELECT Id, Interaction_Id__c, Recording_Ids__c, Diarization_Speakers__c, Call_Purpose__c
            FROM Call_Log__c
            WHERE
                Last_Stage__c NOT IN ('Completed', 'Diarized') AND
                Diarization_Speakers__c != null
                AND Direction__c != 'Internal'
                ORDER BY CreatedDate DESC LIMIT 6
        """
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] != 0:
            record_df = pd.DataFrame(query_response["records"]).drop(
                columns=["attributes"]
            )
            return record_df
        return pd.DataFrame()

    # def process_rows_parallel(self, record_df, max_workers, batch_size):
    #     records = record_df.to_dict(orient="records")
    #     batches = np.array_split(records, len(records) // batch_size + 1)
    #     final_results = []
    #     for batch in batches:
    #         with ThreadPoolExecutor(max_workers=max_workers) as executor:
    #             batch_results = list(executor.map(self.content_class.process_recording_content, batch))
    #             final_results.extend(batch_results)

    #     openai_df = pd.DataFrame(final_results)
    #     merged_df = pd.merge(openai_df, record_df, how='left', on='Interaction_Id__c')
    #     merged_df['Last_Stage__c'] = 'Completed'
    #     merged_df = merged_df[self.columns_needed]
    #     return merged_df

    def process_with_delay(self, row):
        result = self.content_class.process_recording_content(row)
        time.sleep(10)
        return result

    def run(self):
        """
        This function is responsible for following things:
            - Storing Audio files & Diarization text in S3 bucket.
            - Getting Summary, Sentiment, Resolution, Call Reason based on Diarization text.
            - Updating the records with the results.
                value updates to the fields -> columns_needed
        """
        record_df = self.get_records()
        if record_df.empty:
            logger.info(f"No records needed to process openAI methods...")
            return None

        openai_results = record_df.apply(
            lambda row: self.process_with_delay(row), axis=1
        )
        openai_df = pd.DataFrame([sublist for sublist in openai_results])
        merged_df = pd.merge(openai_df, record_df, how="left", on="Interaction_Id__c")
        merged_df = merged_df[self.columns_needed]

        result_df = self.metadata_class.update_metadata(merged_df)

        # merged_df = self.process_rows_parallel(record_df, max_workers=4, batch_size=20)
        # self.metadata_class.update_metadata(merged_df)
