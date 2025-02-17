import json
import requests
from util.config import logger
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass

class EBESurveyServiceClass():

    def __init__(self, surveyId, sf_conn):
        self.surveyId = surveyId
        self.endPoint = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.ANALYTICS_ENDPOINT}/"
            f"{self.surveyId}/"
            f"{RI_EightByEight_Config.DATA_SIZE}"
        )
        self.sf_conn = sf_conn

    def get_record_data_list(self, items):
        temp_data = {}
        interaction_ids = []

        for item in items:
            key = item.get('key')
            value = item.get('value')

            if key == 'interactionIds' and isinstance(value, list):
                interaction_ids = self.cast_list_to_string_list(value)
                continue
            elif key == 'startTime':
                continue
            elif key == 'results' and isinstance(value, list):
                value = self.get_csat_score(value)
            
            if value is not None and str(value).strip() != '':
                temp_data[key] = value

        return self.build_record_list(temp_data, interaction_ids)

   
    def cast_list_to_string_list(self, obj_list):
        """
        Convert a list of objects to a list of strings.
        """
        return [str(obj) for obj in obj_list]
    
    def get_csat_score(self, results_list):
        """
        Extract the CSAT score from the results list.
        """
        for result in results_list:
            if isinstance(result, dict):
                if result.get('questionId') == '4':
                    return result.get('answerDigit')
        return None
    
    def build_record_list(self, temp_data, interaction_ids):
        """
        Create multiple records, each with a single interaction ID.
        """
        records = []
        for interaction_id in interaction_ids:
            record = temp_data.copy()
            record['interactionId'] = interaction_id
            records.append(record)
        
        return records

    def process_survey_details(self, response_data):
        record_data_list = []
        for survey in response_data:
            items = survey.get('items', [])
            record_data_list.extend(self.get_record_data_list(items))
        return record_data_list
    
    def get_survey_details(self, endpoint):
        ebe_token_class = EBETokenServiceClass()
        access_token = ebe_token_class.get_ebe_token()
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        response = requests.get(endpoint, headers=headers)
        return response
    
    # def getSurveyDetailsAll(self):
    #     all_data = []
    #     next_endpoint = self.endPoint

    #     while next_endpoint:
    #         response = self.get_survey_details(next_endpoint)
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
    #         return self.process_survey_details(all_data)
    #     return []
    
    def getSurveyDetails(self):
        response = self.get_survey_details(self.endPoint)
        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch Survey Details. Status: {response.status_code} - {response.text}"
            )
        try:
            logger.info(f"Fetching Survey Details...")
            response_data = response.json()
            if response_data:
                return self.process_survey_details(response_data)
            return []
        except json.JSONDecodeError as e:
            raise Exception(f"Deserialization failed: {str(e)}")