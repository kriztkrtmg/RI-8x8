import pandas as pd
from util.config import logger
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass
from Connector.salesforce_connector import SFConnectionClass
from Services.ebeContentService import EBEContentServiceClass
from Services.ebeMetadataService import EBEMetadataServiceClass

class AIServiceClass():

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

    def get_records(self):
        query_str = f"""
            SELECT Id, Interaction_Id__c, Recording_Ids__c, Diarization_Speakers__c, Last_Stage__c
            FROM Call_Log__c
            WHERE
                Last_Stage__c != 'Completed' AND
                Diarization_Speakers__c != null AND
                Interaction_Creation_Time__c >= {self.start_date} AND
                Interaction_Finished_Time__c <= {self.finish_date}
        """
        # For testing purposes
        # python3 ebe_runner.py -env prod -p openai -s '2025-01-31 00:00:00' -f '2025-01-31 23:59:59'
        # query_str = f"""
        #     SELECT Id, Interaction_Id__c, Recording_Ids__c, Diarization_Speakers__c, Last_Stage__c
        #     FROM Call_Log__c
        #     WHERE
        #         Interaction_Id__c IN (
        #             'int-194be57a8d2-HSNPW1XRQAOkTZ8VYFqCrFQcK-phone-03-renegadeinsurance01',
        #             'int-194bddfc16c-eGumwFQZUTzmgzKReOCwjhp8F-phone-03-renegadeinsurance01'
        #         )
        # """
        query_response = self.sf_conn.query_all(query_str)
        if query_response['totalSize'] != 0:
            record_df = pd.DataFrame(query_response['records']).drop(columns=['attributes'])
            return record_df
        return pd.DataFrame()

    def run(self):

        columns_needed = [
            'Id',
            'Summary__c',
            'Sentiment__c',
            'Resolution__c',
            'Call_Reason_Automated__c',
            'Transcript_Link__c',
            'Last_Stage__c'
        ]

        record_df = self.get_records()
        if record_df.empty:
            logger.info(f"No records needed to process openAI methods...")
            return None
        
        # python3 ebe_runner.py -env prod -p ebe -s '2025-01-31 00:00:00' -f '2025-01-31 23:59:59'
        # record_df = record_df[record_df['Interaction_Id__c'].isin([
        #     'int-194be57a8d2-HSNPW1XRQAOkTZ8VYFqCrFQcK-phone-03-renegadeinsurance01',
        #     'int-194bddfc16c-eGumwFQZUTzmgzKReOCwjhp8F-phone-03-renegadeinsurance01'])]
        
        openai_results = record_df.apply(lambda row: self.content_class.process_recording_content(row), axis=1)
        openai_df = pd.DataFrame([sublist for sublist in openai_results])
        merged_df = pd.merge(openai_df, record_df, how='left', on='Interaction_Id__c')
        merged_df['Last_Stage__c'] = 'Completed'
        merged_df = merged_df[columns_needed]
        self.metadata_class.update_metadata(merged_df)
        # result_df = self.metadata_class.update_metadata(merged_df)