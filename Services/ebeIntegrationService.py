import asyncio
import pandas as pd
from Services.ebeAnalyticsIdService import EBEAnalyticsIdService
from Services.ebeInteractionService import EBEInteractionServiceClass
from Services.ebeSurveyService import EBESurveyServiceClass
from Services.ebeMetadataService import EBEMetadataServiceClass
from Services.ebeRecordingService import EBERecordingServiceClass
from util.config import logger
from Connector.salesforce_connector import SFConnectionClass


class EightByEightIntegration:
    def __init__(self, env, start_date, finish_date, start_date_for_Survey):
        self.env = env
        self.start_date = start_date
        self.finish_date = finish_date
        self.start_date_for_Survey = start_date_for_Survey
        self.sf_conn = SFConnectionClass(env).get_connection()
        self.analytics_class = EBEAnalyticsIdService(
            startDt=start_date,
            finishDt=finish_date,
            startDtForSurvey=start_date_for_Survey,
        )
        self.metadata_class = EBEMetadataServiceClass(self.sf_conn)

    def process_interactions(self):
        interaction_id = self.analytics_class.getId("Interaction", self.start_date)
        interaction_details = EBEInteractionServiceClass(
            interaction_id, self.sf_conn
        ).getInteractionDetails()
        return interaction_details

    def process_surveys(self):
        survey_id = self.analytics_class.getId("Survey", self.start_date_for_Survey)
        survey_details = EBESurveyServiceClass(
            survey_id, self.sf_conn
        ).getSurveyDetails()

        return survey_details

    def process_metadata(self, details, metaType):
        metadata_df = self.metadata_class.get_metadata(details, metaType)
        return metadata_df

    async def get_recording_object_info_async(self, data_frame):
        semaphore = asyncio.Semaphore(10)  # Limit to 10 concurrent tasks
        recording_class = EBERecordingServiceClass()
        interaction_ids = set(data_frame["Interaction_Id__c"])

        interaction_media_dict = data_frame.set_index("Interaction_Id__c")[
            "Media_Type__c"
        ].to_dict()

        async def fetch_recording_object_info(interaction_id, media_type):
            async with semaphore:
                try:
                    recording_object = await recording_class.get_recording_object_info(
                        interaction_id, media_type
                    )
                    if recording_object and len(recording_object) == 2:
                        return interaction_id, recording_object[0], recording_object[1]
                except Exception as e:
                    print(f"Error fetching recording for {interaction_id}: {e}")
                    return interaction_id, None, None

        tasks = [
            fetch_recording_object_info(key, value)
            for key, value in interaction_media_dict.items()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        object_ids_map = {}
        diarization_speaker_map = {}

        for each_result in results:
            if isinstance(each_result, tuple):
                interaction_id, object_id, diarization_speaker = each_result
                if object_id:
                    object_ids_map[interaction_id] = object_id
                if diarization_speaker:
                    diarization_speaker_map[interaction_id] = diarization_speaker

        data_frame["Recording_Ids__c"] = data_frame["Interaction_Id__c"].map(
            object_ids_map
        )
        data_frame["Diarization_Speakers__c"] = data_frame["Interaction_Id__c"].map(
            diarization_speaker_map
        )
        return data_frame

    def temp_func_for_patches(self, record_df):
        query_str = "SELECT Id, Interaction_Id__c from Call_Log__c"
        query_response = self.sf_conn.query_all(query_str)
        if query_response["totalSize"] != 0:
            response_df = pd.DataFrame(query_response["records"]).drop(
                columns=["attributes"]
            )
            record_df = record_df[
                record_df["Interaction_Id__c"].isin(response_df["Interaction_Id__c"])
            ]
            merged_df = pd.merge(
                record_df, response_df, on="Interaction_Id__c", how="left"
            )
            return merged_df
        return record_df

    def run(self):
        interaction_details = self.process_interactions()
        if interaction_details:
            interaction_df = self.process_metadata(interaction_details, "Interaction")
            # interaction_df = self.temp_func_for_patches(interaction_df)
            # interaction_df.to_csv("Patched.csv", index=False)

            logger.info(f"Fetching recording objects of interaction details...")
            interaction_df = interaction_df[interaction_df["Customer_Number__c"] != "9999999999"]
            interaction_df = asyncio.run(
                self.get_recording_object_info_async(interaction_df)
            )

            logger.info(f"Inserting Call_Log__c records with Interaction Details...")
            result_df = self.metadata_class.insert_metadata(interaction_df)
        else:
            print("No new interactions found.")

        survey_details = self.process_surveys()
        if survey_details:
            survey_df = self.process_metadata(survey_details, "Survey")
            if survey_df.empty:
                print("No survey information to update.")
            else:
                logger.info(f"Updating Call_Log__c records with Survey Details...")
                result_df = self.metadata_class.update_metadata(survey_df)
        else:
            print("No survey details found.")
