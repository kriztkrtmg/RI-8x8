import os
import json
import time
import requests
from configparser import ConfigParser

from util.config import logger
from Config.openai_config import RI_OpenAI_Config


class OpenAIAgentService:
    """
    Service class for interacting with the OpenAI Assistants v2 API.
    Manages thread lifecycle, message posting, assistant execution, and result retrieval.
    """

    def __init__(self):
        self.api_key = self._load_api_key()
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "OpenAI-Beta": "assistants=v2",
            "Content-Type": "application/json",
        }

    def _load_api_key(self):
        """
        Load OpenAI API key from configuration file.

        Returns:
            str: The OpenAI API key.
        """
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
            "Config",
            "creds_config.ini",
        )
        config = ConfigParser(interpolation=None)
        config.read(config_path)
        return config.get("OPENAI", "api_key")

    def _make_request(self, method, url, **kwargs):
        """
        Helper method to send an HTTP request and handle errors.

        Args:
            method (str): HTTP method (GET, POST, etc.)
            url (str): URL endpoint
            **kwargs: Additional arguments for `requests.request`

        Returns:
            dict: JSON response from the API
        """
        try:
            response = requests.request(method, url, headers=self.headers, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"HTTP request failed: {e}")
            raise

    def create_thread(self):
        """
        Create a new conversation thread.

        Returns:
            str: Thread ID.
        """
        response = self._make_request("POST", RI_OpenAI_Config.CREATE_THREAD, json={})
        return response.get("id")

    def add_message_to_thread(self, thread_id, message):
        """
        Add a message to a specific thread.

        Args:
            thread_id (str): Thread ID.
            message (str): User message.

        Returns:
            str: Message ID.
        """
        payload = {"role": "user", "content": message}
        url = RI_OpenAI_Config.ADD_MESSAGE_TO_THREAD.format(thread_id=thread_id)
        response = self._make_request("POST", url, json=payload)
        return response.get("id")

    def run_assistant(self, thread_id, assistant_id):
        """
        Initiate assistant execution on the thread.

        Args:
            thread_id (str): Thread ID.
            assistant_id (str): Assistant ID.

        Returns:
            str: Run ID.
        """
        url = RI_OpenAI_Config.RUN_ASSISTANT.format(thread_id=thread_id)
        payload = {"assistant_id": assistant_id}
        response = self._make_request("POST", url, json=payload)
        return response.get("id")

    def check_run_status(self, thread_id, run_id):
        """
        Check the current status of a run.

        Args:
            thread_id (str): Thread ID.
            run_id (str): Run ID.

        Returns:
            str: Run status ("queued", "in_progress", "completed", etc.)
        """
        url = RI_OpenAI_Config.CHECK_RUN_STATUS.format(
            thread_id=thread_id, run_id=run_id
        )
        response = self._make_request("GET", url)
        return response.get("status")

    def wait_for_completion(self, thread_id, run_id, timeout=60, interval=5):
        """
        Poll run status until completion or timeout.

        Args:
            thread_id (str): Thread ID.
            run_id (str): Run ID.
            timeout (int): Maximum wait time in seconds.
            interval (int): Polling interval in seconds.

        Returns:
            str: Final run status.

        Raises:
            TimeoutError: If the operation does not complete in time.
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            status = self.check_run_status(thread_id, run_id)
            if status == "completed":
                return status
            remaining_time = timeout - (time.time() - start_time)
            if remaining_time <= 0:
                break
            time.sleep(min(interval, remaining_time))
        raise TimeoutError("Run did not complete in the allocated time.")

    def check_response(self, thread_id):
        """
        Retrieve the assistant's response messages from the thread.

        Args:
            thread_id (str): Thread ID.

        Returns:
            str: Assistant's message content.
        """
        url = RI_OpenAI_Config.CHECK_RESPONSE.format(thread_id=thread_id)
        response = self._make_request("GET", url)
        try:
            return response["data"][0]["content"][0]["text"]["value"]
        except (KeyError, IndexError) as e:
            logger.error(f"Error parsing assistant response: {e}")
            raise ValueError("Unexpected response format from assistant.")

    def get_call_assessment_response(self, call_purpose, complete_diarization):
        """
        Orchestrates the entire process of creating a thread, adding a message,
        running the assistant, and retrieving the response.

        Args:
            call_purpose (str): Purpose of the call (e.g., "Risk Review Call").
            complete_diarization (str): Full transcription or content to analyze.

        Returns:
            str: Final message returned by the assistant.
        """
        assistant_id = RI_OpenAI_Config.ASSISTANT_ID.get(
            "RISK_REVIEW_CALL_QA"
            if call_purpose == "Risk Review Call"
            else "OTHERS_CALL_QA"
        )

        thread_id = self.create_thread()
        self.add_message_to_thread(thread_id, complete_diarization)
        run_id = self.run_assistant(thread_id, assistant_id)
        self.wait_for_completion(thread_id, run_id)

        return json.loads(self.check_response(thread_id))
