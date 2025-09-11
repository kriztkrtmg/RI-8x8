import json
import requests
from Services.ebeTokenService import EBETokenServiceClass
from Config.ebe_config import RI_EightByEight_Config


class EBEAnalyticsIdService:

    def __init__(self, **kwargs):
        self.startDt = kwargs.get("startDt")
        self.finishDt = kwargs.get("finishDt")
        self.startDtForSurvey = kwargs.get("startDtForSurvey")
        self.endPoint = f"{RI_EightByEight_Config.BASE_URL}/{RI_EightByEight_Config.ANALYTICS_ENDPOINT}"

    def buildRequestBodyMap(self, analyticsType, startingDt):
        """Dynamic request body builder.

        Args:
            analyticsType (str): Interaction / Survey
            startingDt (str): string represention of start time

        Returns:
            dict: request json
        """

        # Convert datetime objects to ISO format strings for JSON serialization
        def format_date(date_obj, is_start_date=True):
            if hasattr(date_obj, "strftime"):
                # Use ISO 8601 format with Z suffix as used in the main runner
                return (
                    date_obj.strftime("%Y-%m-%dT%H:%M:%S.000Z")
                    if is_start_date
                    else date_obj.strftime("%Y-%m-%dT%H:%M:%S.999Z")
                )
            return str(date_obj)

        config_map = {
            "Interaction": {
                "title": RI_EightByEight_Config.INTERACTION_TITLE,
                "type": RI_EightByEight_Config.INTERACTION_TYPE,
                "metrics": RI_EightByEight_Config.INTERACTION_METRICS,
                "searchQuery": RI_EightByEight_Config.INTERACTION_FILTER_QUERY,
                "includeParticipants": True,
            },
            "Survey": {
                "title": RI_EightByEight_Config.SURVEY_TITLE,
                "type": RI_EightByEight_Config.SURVEY_TYPE,
                "metrics": RI_EightByEight_Config.SURVEY_METRICS,
                "searchQuery": RI_EightByEight_Config.SURVEY_SEARCH_QUERY,
            },
        }
        request_body_map = {
            "dateRange": {
                "start": format_date(startingDt, True),
                "end": format_date(self.finishDt, False),
            },
            "timezone": RI_EightByEight_Config.TIME_ZONE,
        }

        if analyticsType in config_map:
            selected_config = config_map[analyticsType]
            request_body_map.update(selected_config)

        return request_body_map

    def getId(self, analyticsType, startingDt):
        """_summary_

        Args:
            analyticsType (str): Interaction / Survey
            startingDt (str): string represention of start time

        Returns:
            int: Analytics Id from response
        """
        ebe_token_class = EBETokenServiceClass()
        access_token = ebe_token_class.get_ebe_token()

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        request_body = self.buildRequestBodyMap(analyticsType, startingDt)

        response = requests.post(self.endPoint, headers=headers, json=request_body)

        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch ID. Status: {response.status_code} - {response.text}"
            )
        try:
            response_data = response.json()
            analytics_id = response_data.get("id")
            if not analytics_id:
                raise Exception(RI_EightByEight_Config.ANALYTICS_RESPONSE_EXCEPTION)
            return analytics_id
        except json.JSONDecodeError as e:
            raise Exception(f"Deserialization failed: {str(e)}")
