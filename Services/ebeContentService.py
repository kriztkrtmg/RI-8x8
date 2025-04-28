import os
import boto3
import httpx
from util.config import logger
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass
from Services.openAIService import OpenAIServiceClass


class EBEContentServiceClass:

    def __init__(self, env):
        self.get_id_endpoint = (
            f"{RI_EightByEight_Config.BASE_URL}/"
            f"{RI_EightByEight_Config.RECORDING_OBJECT_CONTENT_ENDPOINT}"
        )
        self.token_class = EBETokenServiceClass()
        self.s3_client = boto3.client("s3")
        self.bucket_name = (
            "ri.data.eightbyeight.prod"
            if env == "prod"
            else "ri.data.eightbyeight.nonprod"
        )
        self.txt_file_name = "complete_diarization.txt"
        self.s3_url = "https://s3.us-east-1.amazonaws.com"
        self.file_dir = os.path.dirname(os.path.realpath(__file__))
        self.root_dir = os.path.dirname(os.path.realpath(self.file_dir))

        self.open_ai_class = OpenAIServiceClass()

    def check_file_exists(self, file_key):
        response = self.s3_client.list_objects_v2(
            Bucket=self.bucket_name, Prefix=file_key, MaxKeys=1
        )
        if "Contents" in response:
            for obj in response["Contents"]:
                if obj["Key"] == file_key:
                    return True
        return False

    def create_s3_folder(self, folder_key):
        """Check folder existence and create a new folder if doesn't exist

        Args:
            folder_key (str): Folder Name = interactionId/

        Returns:
            bool: return True if folder exists or created successfully
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name, Prefix=folder_key, MaxKeys=1
            )
            if "Contents" not in response:
                return True
            self.s3_client.put_object(Bucket=self.bucket_name, Key=folder_key)
            return True
        except Exception as e:
            logger.error(f"Error creating folder {folder_key}: {str(e)}")
            return False

    def upload_audio_to_s3(self, file_key, response):
        """Uploads audio file to S3 bucket in given folder

        Args:
            file_key (str): folder_name/file_name
            response (api_response_data): response data from 8x8 recording content
        """
        if not self.check_file_exists(file_key):
            self.s3_client.put_object(
                Bucket=self.bucket_name, Key=file_key, Body=response.content
            )

    def store_diarization_text(self, folder_key, diarized_content):
        """Store the diarization text in the given folder of S3 bucket.

        Args:
            folder_key (str): S3 folder name
            diarized_content (str): Diarizated text

        Returns:
            str: Returns diarized text url -> Transcript_Link__c
        """
        file_key = f"{folder_key}{self.txt_file_name}"
        try:
            if not self.check_file_exists(file_key):
                self.s3_client.put_object(
                    Bucket=self.bucket_name,
                    Key=file_key,
                    Body=diarized_content,
                    ContentType="text/plain",
                )
                # ContentDisposition=f"attachment; filename={self.txt_file_name}"
                # If we set ContentDisposition, then it will be downloaded.
                # If we don't set ContentDisposition, then it will be displayed in the browser new tab.
            object_url = f"{self.s3_url}/{self.bucket_name}/{file_key}"
            return object_url
        except Exception as e:
            logger.error(f"Error storing diarization text for {folder_key}: {str(e)}")
            return None

    def store_audio_and_get_diarize(
        self, folder_key, recordingId, agent_name, diarization_needed
    ):

        ebe_token = self.token_class.get_ebe_token()
        headers = {"Authorization": f"Bearer {ebe_token}"}
        full_url = f"{self.get_id_endpoint}/{recordingId}/content"

        with httpx.Client() as client:
            response = client.get(full_url, headers=headers)

        if response.status_code == 200:
            content_disposition = response.headers.get("content-disposition", "")
            filename = content_disposition.split("filename=")[-1].strip('"')
            file_key = f"{folder_key}{filename}"

            self.upload_audio_to_s3(file_key, response)

            # Due to timeframe, response data binary transformation is yet to be done.
            # So, for now we are temporarily storing the file and remove it once it is transcribed.
            if diarization_needed:
                temp_file_path = os.path.join(self.root_dir, "util", filename)
                with open(temp_file_path, "wb") as file:
                    file.write(response.content)
                return self.open_ai_class.get_diarization(temp_file_path, agent_name)
        return None

    def process_recording_content(self, record):
        """Process each interaction record for Audio & Text storing in S3 and OpenAI processing

        Args:
            record (pandas.Series): Single record of Salesforce Call_Log__c object.

        Returns:
            dict: Contains the needed information
        """
        interactionId = record["Interaction_Id__c"]
        data = {
            "Interaction_Id__c": interactionId,
            "Transcript_Link__c": None,
            "Summary__c": "There is no audio or transcript available for this call",
            "Sentiment__c": None,
            "Call_Reason_Automated__c": None,
            "Resolution__c": None,
            "Last_Stage__c": "Beginning",
            "Audio_File__c": f"{self.s3_url}/{self.bucket_name}/{interactionId}/{interactionId}.mp3",
        }

        # Recording_Ids__c and Diarization_Speakers__c have string values in csv format.
        # We convert them to list of strings
        recordingIds = record["Recording_Ids__c"].split(", ")
        diarizationSpeakers = record["Diarization_Speakers__c"].split(", ")

        # Creating a new folder in S3 for each interaction - folder name = interactionId
        folder_key = f"{interactionId}/"
        if not self.create_s3_folder(folder_key):
            return data

        if len(recordingIds) > 1:
            self.store_audio_and_get_diarize(
                folder_key, recordingIds[0], diarizationSpeakers[0], False
            )
            recordingIds = recordingIds[1:]
            diarizationSpeakers = diarizationSpeakers[1:]

        # Each indexed item of recordingIds and diarizationSpeakers are converted to dict
        # This is done because data is stored in this way while procesing 8x8 records earlier.
        diarization_texts = [
            self.store_audio_and_get_diarize(folder_key, rec_id, speaker, True)
            for rec_id, speaker in zip(recordingIds, diarizationSpeakers)
        ]

        diarization_texts = [text for text in diarization_texts if text is not None]
        if not diarization_texts:
            print(f"No diarization text for {interactionId}, skipping upload.")
            data["Last_Stage__c"] = "Diarized"
            return data

        cleaned_texts = [text.strip("```") for text in diarization_texts]
        complete_diarization = f"``` {' '.join(cleaned_texts)} ```"

        if complete_diarization:
            data["Transcript_Link__c"] = self.store_diarization_text(
                folder_key, complete_diarization
            )

            # Old Method - Hits 4 times api calls - Cost Increase
            # data['Summary__c'] = self.open_ai_class.get_category_response(complete_diarization, 'summary')
            # data['Sentiment__c'] = self.open_ai_class.get_category_response(complete_diarization, 'sentiment')
            # data['Call_Reason_Automated__c'] = self.open_ai_class.get_category_response(complete_diarization, 'call_reason')
            # data['Resolution__c'] = self.open_ai_class.get_category_response(complete_diarization, 'resolution')

            # New Method - Hit 1 time api call - Cost Effective
            temp_data_json = self.open_ai_class.get_all_category_response(
                complete_diarization
            )
            data["Summary__c"] = temp_data_json.get(
                "summary", "There is no audio or transcript available for this call"
            )
            data["Sentiment__c"] = temp_data_json.get("sentiment", None)
            data["Call_Reason_Automated__c"] = temp_data_json.get("call_reason", None)
            data["Resolution__c"] = temp_data_json.get("resolution", None)
            data["Last_Stage__c"] = "Completed"

        return data
