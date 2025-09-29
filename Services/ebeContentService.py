import os
import re
import boto3
import httpx
from util.config import logger
from Config.ebe_config import RI_EightByEight_Config
from Services.ebeTokenService import EBETokenServiceClass
from Services.openAIService import OpenAIServiceClass
from Services.openAIAgentService import OpenAIAgentService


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

    def parse_call_qa_response(self, call_purpose, complete_diarization):
        """
        Parses the call quality assessment (QA) response for a given call purpose and complete diarization input.

        This function interacts with the OpenAIAgentService to fetch the call assessment results
        and then maps the structured response into a dictionary compatible with Salesforce field API names.

        The function handles both general QA sections and purpose-specific QA sections. For example,
        a "Risk Review Call" will map different assessment criteria than other types of calls.

        Args:
            call_purpose (str): The purpose of the call, which determines which additional assessment
                                sections should be included (e.g., "Risk Review Call").
            complete_diarization (str): The full diarization (transcription and speaker segmentation) of the call.

        Returns:
            dict: A dictionary where keys are Salesforce field API names and values are the corresponding
                QA scores or comments extracted from the OpenAIAgentService response.

        Example Output:
            {
                "Final_Score_5_Scale__c": 4,
                "Greeting_and_Call_Opening__c": 3,
                "Risk_Review_Coverage_Evaluation_Score__c": 5,
                ...
            }

        Notes:
            - If the `response` from the OpenAIAgentService is None or empty, an empty dictionary is returned.
            - Scores and comments are grouped by general sections and conditional sections based on the call purpose.
            - Special handling is done for `script_adherence_failures`, which are concatenated into a sentence.
        """
        call_qa_response = {}
        response = OpenAIAgentService().get_call_assessment_response(
            call_purpose, complete_diarization
        )

        if not response:
            return call_qa_response

        # Direct mappings
        for key, sf_field in {
            "final_score_5_scale": "Final_Score_5_Scale__c",
            "final_score_100_scale": "Final_Score_100_Scale__c",
            "action_plan": "Action_Plan__c",
            "overall_comments": "Overall_Comments__c",
            "outcome": "Call_Status__c",
            "emailSubject": "Email_Subject__c",
            "emailBody": "Email_Body__c",
            "smsMessage": "SMS_Body__c",
        }.items():
            if key == "emailBody":
                # Special handling for email body to ensure the content is properly sanitized
                content = response.get(key, "").strip()
                # Step 1: Replace escaped characters like \\n, \\r, \\t with space
                content = (
                    content.replace("\\n", " ").replace("\\r", " ").replace("\\t", " ")
                )

                # Step 2: Remove ASCII control characters except for newlines/tabs if needed
                content = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", content)

                # Step 3: Replace <p> and </p> with <p class="email-text"> and </p>
                content = re.sub(
                    r"<p(?![^>]*class=)", r'<p class="email-text"', content
                )

                # Step 4: Normalize spaces
                content = re.sub(r"\s{2,}", " ", content).strip()

                # Step 5: Add <br/> after every closing </p> tag
                content = re.sub(r"</p>", r"</p><br/>", content)

                call_qa_response[sf_field] = content
            else:
                call_qa_response[sf_field] = response.get(key)

        scores = response.get("scores", {})

        # General sections
        for section, fields in {
            "greeting_and_call_opening": {
                "score": "Greeting_and_Call_Opening_Score__c",
                "comments": "Greeting_and_Call_Opening_Comments__c",
            },
            "verification_and_compliance": {
                "score": "Verification_and_Compliance_Score__c",
                "comments": "Verification_and_Compliance_Comments__c",
            },
            "communication_quality": {
                "score": "Communication_Quality_Score__c",
                "comments": "Communication_Quality_Comments__c",
            },
        }.items():
            if section_data := scores.get(section):
                call_qa_response[fields["score"]] = section_data.get("score")
                call_qa_response[fields["comments"]] = section_data.get("comments")

        if call_purpose == "Risk Review Call":
            review_sections = {
                "addressed_price_and_motivator": {
                    "score": "Addressed_Price_and_Motivator_Score__c",
                    "comments": "Addressed_Price_and_Motivator_Comments__c",
                },
                "risk_review_and_coverage_evaluation": {
                    "score": "Risk_Review_Coverage_Evaluation_Score__c",
                    "comments": "Risk_Review_Coverage_Evaluation_Comments__c",
                },
                "remarketing_decision_and_explanation": {
                    "score": "RM_Decision_and_Explanation_Score__c",
                    "comments": "RM_Decision_and_Explanation_Comments__c",
                },
                "cross_sell_opportunity": {
                    "score": "Cross_Sell_Opportunity_Score__c",
                    "comments": "Cross_Sell_Opportunity_Comments__c",
                },
                "call_closing_and_next_steps": {
                    "score": "Call_Closing_and_Next_Steps_Score__c",
                    "comments": "Call_Closing_and_Next_Steps_Comments__c",
                },
            }
        else:
            review_sections = {
                "request_identification": {
                    "score": "Request_Identification_Score__c",
                    "comments": "Request_Identification_Comments__c",
                },
                "empathy_and_engagement": {
                    "score": "Empathy_and_Engagement_Score__c",
                    "comments": "Empathy_and_Engagement_Comments__c",
                },
                "adherence_to_policies": {
                    "score": "Adherence_to_Policies_Score__c",
                    "comments": "Adherence_to_Policies_Comments__c",
                    "script_adherence_failures": "Script_Adherence_Failures__c",
                },
                "call_outcome": {
                    "score": "Call_Outcome_Score__c",
                    "comments": "Call_Outcome_Comments__c",
                },
                "additional_opportunities": {
                    "score": "Additional_Opportunities_Score__c",
                    "comments": "Additional_Opportunities_Comments__c",
                },
            }

        for section, fields in review_sections.items():
            if section_data := scores.get(section):
                for key, sf_field in fields.items():
                    if key == "script_adherence_failures":
                        call_qa_response[sf_field] = (
                            ". ".join(
                                s.strip().rstrip(".")
                                for s in section_data.get(key)
                                if s.strip()
                            )
                            + "."
                        )
                    else:
                        call_qa_response[sf_field] = section_data.get(key)

        return call_qa_response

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
                # Use writable temp directory (Lambda-compatible)
                if os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
                    # Running in Lambda - use /tmp directory
                    temp_dir = '/tmp'
                    logger.info(f"Lambda detected - using temp directory: {temp_dir}")
                else:
                    # Running locally - use util directory
                    temp_dir = os.path.join(self.root_dir, "util")
                    logger.info(f"Local execution - using temp directory: {temp_dir}")
                temp_file_path = os.path.join(temp_dir, filename)
                logger.info(f"Full temp file path: {temp_file_path}")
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
            "Final_Score_5_Scale__c": None,
            "Final_Score_100_Scale__c": None,
            "Action_Plan__c": None,
            "Overall_Comments__c": None,
            "Call_Status__c": None,
            "Email_Subject__c": None,
            "Email_Body__c": None,
            "SMS_Body__c": None,
            "Greeting_and_Call_Opening_Score__c": 0,
            "Greeting_and_Call_Opening_Comments__c": None,
            "Verification_and_Compliance_Score__c": 0,
            "Verification_and_Compliance_Comments__c": None,
            "Communication_Quality_Score__c": 0,
            "Communication_Quality_Comments__c": None,
            "Request_Identification_Score__c": 0,
            "Request_Identification_Comments__c": None,
            "Empathy_and_Engagement_Score__c": 0,
            "Empathy_and_Engagement_Comments__c": None,
            "Adherence_to_Policies_Score__c": 0,
            "Adherence_to_Policies_Comments__c": None,
            "Script_Adherence_Failures__c": None,
            "Call_Outcome_Score__c": 0,
            "Call_Outcome_Comments__c": None,
            "Additional_Opportunities_Score__c": 0,
            "Additional_Opportunities_Comments__c": None,
            "Addressed_Price_and_Motivator_Score__c": 0,
            "Addressed_Price_and_Motivator_Comments__c": None,
            "Risk_Review_Coverage_Evaluation_Score__c": 0,
            "Risk_Review_Coverage_Evaluation_Comments__c": None,
            "RM_Decision_and_Explanation_Score__c": 0,
            "RM_Decision_and_Explanation_Comments__c": None,
            "Cross_Sell_Opportunity_Score__c": 0,
            "Cross_Sell_Opportunity_Comments__c": None,
            "Call_Closing_and_Next_Steps_Score__c": 0,
            "Call_Closing_and_Next_Steps_Comments__c": None,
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
            logger.info(f"No diarization text for {interactionId}, skipping upload.")
            data["Last_Stage__c"] = "Diarized"
            return data

        cleaned_texts = [text.strip("```") for text in diarization_texts]
        complete_diarization = f"``` {' '.join(cleaned_texts)} ```"

        if complete_diarization:
            data.update(
                self.parse_call_qa_response(
                    record["Call_Purpose__c"], complete_diarization
                )
            )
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
