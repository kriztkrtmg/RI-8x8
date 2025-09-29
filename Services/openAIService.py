import os
import re
import json

# import librosa
from openai import OpenAI
from util.config import logger
from configparser import ConfigParser
from Config.openai_config import RI_OpenAI_Config


class OpenAIServiceClass:

    def __init__(self):
        self.txt_file_name = "complete_diarization.txt"
        self.file_dir = os.path.dirname(os.path.realpath(__file__))
        self.root_dir = os.path.dirname(os.path.realpath(self.file_dir))
        self.config_file_path = os.path.join(
            self.root_dir, "Config", "creds_config.ini"
        )
        # Use writable temp directory (Lambda-compatible)
        if os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
            # Running in Lambda - use /tmp directory
            temp_dir = '/tmp'
        else:
            # Running locally - use util directory
            temp_dir = os.path.join(self.root_dir, "util")
        self.temp_file_path = os.path.join(temp_dir, "temp_audio.mp3")

        CONFIG = ConfigParser()
        CONFIG.read(self.config_file_path)
        self.config = CONFIG
        self.config = self.config["OPENAI"]
        self.api_key = self.config["api_key"]
        self.openai_client = OpenAI(api_key=self.api_key)

    def get_chat_answer(self, prompt_command, prompt_data):
        """Generates a chat answer

        Args:
            prompt_command (str): Prompt command to OpenAI about what needs to be done.
            prompt_data (str): Diarized text

        Returns:
            str: Required answer by OpenAI based on prompt command by analyzing prompt data
        """
        try:
            completion = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": prompt_command},
                    {"role": "user", "content": prompt_data},
                ],
            )
            response_text = completion.choices[0].message.content
            return response_text
        except Exception as e:
            logger.error(f"Error occurred while getting chat answer: {str(e)}")
            return None

    def diarize_recording(self, transcripted_text, agent_name):
        """Convert transcripted text to diarized text form.

        Args:
            transcripted_text (str): Transcriped text from speech-text conversion
            agent_name (str): Agent Name for diarization.

        Returns:
            str: Diarized text
        """
        diarization_prompt = RI_OpenAI_Config.get_diarization_prompt(
            agent_name=agent_name
        )
        diarized_str = self.get_chat_answer(diarization_prompt, transcripted_text)
        return diarized_str

    def post_process_response(self, method, response_data):

        if not isinstance(response_data, str):
            return response_data

        normalized_response = response_data.lower()

        # Since Resolution is Picklist in Salesforce, we need to convert into picklist values
        # Because sometimes chat response doesn't have exact string as "Unresolved" or "Resolved"
        if method == "resolution":
            return "Unresolved" if "unresolved" in normalized_response else "Resolved"

        # Since Sentiment is Picklist in Salesforce, we need to convert into picklist values
        # Because sometimes chat response doesn't have exact string as "Positive", "Negative" or "Neutral"
        if method == "sentiment":
            if "positive" in normalized_response:
                return "Positive"
            elif "negative" in normalized_response:
                return "Negative"
            return "Neutral"

        if method == "call_reason":
            keyword_map = {
                "payment": "Payment Inquiry",
                "mortgage": "Mortgage Updates",
                "coverage": "Policy Inquiry / Coverage Questions",
                "endorsement": "Endorsement",
                "renewal": "Renewal / Remarket",
                "remarket": "Renewal / Remarket",
                "cancellation": "Policy Cancellation",
                "business": "New Business",
                "claims": "Claims",
                "marketing": "Marketing / Spam",
                "spam": "Marketing / Spam",
                "complaint": "Complaint / Feedback",
                "feedback": "Complaint / Feedback",
                "document": "Policy Document Request (COI / POI / Dec Page / Auto ID Card)",
            }
            for keyword, category in keyword_map.items():
                if keyword in normalized_response:
                    return category
            return "Unknown"

    def get_category_response(self, diarized_text, method):
        prompt_map = {
            "summary": RI_OpenAI_Config.SUMMARY_PROMPT,
            "call_reason": RI_OpenAI_Config.REASONING_PROMPT,
            "resolution": RI_OpenAI_Config.RESOLUTION_PROMPT,
            "sentiment": RI_OpenAI_Config.SENTIMENT_PROMPT,
        }
        prompt_command = prompt_map.get(method)
        response_data = self.get_chat_answer(prompt_command, diarized_text)
        if method in {"resolution", "sentiment"}:
            response_data = self.post_process_response(method, response_data)
        return response_data

    def get_all_category_response(self, diarized_text):

        prompt_command = RI_OpenAI_Config.FULL_PROMPT
        response_data = self.get_chat_answer(prompt_command, diarized_text)

        summary_match = re.search(r"summary=(.*?)(?=\s*sentiment=)", response_data)
        sentiment_match = re.search(r"sentiment=([\w\s]+)", response_data)
        resolution_match = re.search(r"resolution=([\w\s]+)", response_data)
        call_reason_match = re.search(r"call_reason=([\w\s/]+)", response_data)

        summary = summary_match.group(1).strip() if summary_match else None

        sentiment = sentiment_match.group(1).strip() if sentiment_match else None
        sentiment = self.post_process_response("sentiment", sentiment)

        resolution = resolution_match.group(1).strip() if resolution_match else None
        resolution = self.post_process_response("resolution", resolution)

        call_reason = call_reason_match.group(1).strip() if call_reason_match else None
        call_reason = self.post_process_response("call_reason", call_reason)

        output_json = {
            "summary": summary,
            "sentiment": sentiment,
            "resolution": resolution,
            "call_reason": call_reason,
        }
        return output_json

    def get_transcriptions(self, file_path):
        """
        Converts audio speech to text representation
        Removes the audio file after conversion

        Args:
            file_path (str): Path of temporary file

        Returns:
            str: Text representation of audio file
        """
        try:
            with open(file_path, "rb") as audio_file:

                # Check length of audio file
                # audio_duration = librosa.get_duration(path=file_path)
                # Avoid transcription to save the cost
                # if audio_duration < 10:
                #     return None

                # Speech to text conversion
                transcription = self.openai_client.audio.transcriptions.create(
                    file=audio_file, model="whisper-1", response_format="verbose_json"
                )
            segments_dict = [
                segment.model_dump(mode="json") for segment in transcription.segments
            ]
            segments_str = json.dumps(segments_dict)
            return segments_str
        except Exception as e:
            logger.error(f"Error occurred while getting transcriptions: {str(e)}")
            return None
        finally:
            os.remove(file_path)

    def get_diarization(self, file_path, agent_name):
        diarized_text = None
        if not os.path.exists(file_path):
            return None
        if os.path.getsize(file_path) > 21000000:
            logger.info(f"File size is greater than ~21MB, skipping transcription...")
            os.remove(file_path)
            return None

        # Get the text response from the speech
        transcripted_text = self.get_transcriptions(file_path)
        if transcripted_text is None:
            return None

        # Convert the raw text response into a diarized text
        diarized_text = self.diarize_recording(transcripted_text, agent_name)
        return diarized_text
