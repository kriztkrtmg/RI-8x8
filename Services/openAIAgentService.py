import os
import json
import time
import requests
from configparser import ConfigParser

from util.config import logger, SGException
from Config.openai_config import RI_OpenAI_Config


class OpenAIAgentService:
    """
    Service class to interact with OpenAI Assistant API for generating call quality assessments.

    Responsibilities:
    - Load API credentials.
    - Manage thread and message lifecycle.
    - Trigger and monitor assistant runs.
    - Retrieve responses from assistant.
    - Handle errors with scoped SGExceptions.
    """

    def __init__(self):
        """
        Initialize the OpenAIAgentService by loading API credentials and setting headers.

        Raises:
            SGException: If initialization or credential loading fails.
        """
        try:
            logger.info("Initializing OpenAIAgentService...")
            self.api_key = self._load_api_key()
            self.headers = {
                "Authorization": f"Bearer {self.api_key}",
                "OpenAI-Beta": "assistants=v2",
                "Content-Type": "application/json",
            }
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            raise SGException(
                "Failed to initialize OpenAIAgentService", "INIT", error=e
            )

    def _load_api_key(self):
        """
        Load the OpenAI API key from a config file.

        Returns:
            str: The API key.

        Raises:
            SGException: If the config file or key is missing.
        """
        try:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
                "Config",
                "creds_config.ini",
            )
            logger.debug(f"Reading API key from: {config_path}")
            config = ConfigParser(interpolation=None)
            config.read(config_path)
            return config.get("OPENAI", "api_key")
        except Exception as e:
            logger.error(f"Failed to load API key: {e}")
            raise SGException("Failed to load API key", "CONFIG", error=e)

    def _make_request(self, method, url, **kwargs):
        """
        Perform a generic HTTP request to the OpenAI API.

        Args:
            method (str): HTTP method (e.g., 'GET', 'POST').
            url (str): Target URL.
            **kwargs: Additional arguments for the request.

        Returns:
            dict: Parsed JSON response.

        Raises:
            SGException: On request failure.
        """
        try:
            logger.debug(f"Making {method} request to {url} with {kwargs}")
            response = requests.request(method, url, headers=self.headers, **kwargs)
            response.raise_for_status()
            logger.debug(f"Response received: {response.status_code}")
            return response.json()
        except requests.RequestException as e:
            logger.error(f"HTTP request failed: {e}")
            raise SGException("HTTP request failed", "API_REQUEST", error=e)

    def create_thread(self):
        """
        Create a new thread for conversation with the assistant.

        Returns:
            str: Thread ID.

        Raises:
            SGException: On failure to create a thread.
        """
        try:
            logger.info("Creating a new thread...")
            response = self._make_request(
                "POST", RI_OpenAI_Config.CREATE_THREAD, json={}
            )
            return response.get("id")
        except Exception as e:
            raise SGException("Failed to create thread", "CREATE_THREAD", error=e)

    def add_message_to_thread(self, thread_id, message):
        """
        Add a user message to the specified thread.

        Args:
            thread_id (str): The thread ID.
            message (str): The message content.

        Returns:
            str: Message ID.

        Raises:
            SGException: On failure to add message.
        """
        try:
            logger.info(f"Adding message to thread {thread_id}...")
            payload = {"role": "user", "content": message}
            url = RI_OpenAI_Config.ADD_MESSAGE_TO_THREAD.format(thread_id=thread_id)
            response = self._make_request("POST", url, json=payload)
            return response.get("id")
        except Exception as e:
            raise SGException("Failed to add message to thread", "ADD_MESSAGE", error=e)

    def run_assistant(self, thread_id, assistant_id):
        """
        Trigger the assistant to run on a thread.

        Args:
            thread_id (str): The thread ID.
            assistant_id (str): The assistant ID.

        Returns:
            str: Run ID.

        Raises:
            SGException: On failure to run assistant.
        """
        try:
            logger.info(f"Running assistant {assistant_id} for thread {thread_id}...")
            url = RI_OpenAI_Config.RUN_ASSISTANT.format(thread_id=thread_id)
            payload = {"assistant_id": assistant_id}
            response = self._make_request("POST", url, json=payload)
            return response.get("id")
        except Exception as e:
            raise SGException("Failed to run assistant", "RUN_ASSISTANT", error=e)

    def check_run_status(self, thread_id, run_id):
        """
        Check the status of a running assistant.

        Args:
            thread_id (str): The thread ID.
            run_id (str): The run ID.

        Returns:
            str: Run status (e.g., 'in_progress', 'completed').

        Raises:
            SGException: On failure to check run status.
        """
        try:
            logger.debug(f"Checking status of run {run_id} in thread {thread_id}...")
            url = RI_OpenAI_Config.CHECK_RUN_STATUS.format(
                thread_id=thread_id, run_id=run_id
            )
            response = self._make_request("GET", url)
            return response.get("status")
        except Exception as e:
            raise SGException("Failed to check run status", "CHECK_STATUS", error=e)

    def wait_for_completion(self, thread_id, run_id, timeout=120, interval=5):
        """
        Wait for an assistant run to complete.

        Args:
            thread_id (str): The thread ID.
            run_id (str): The run ID.
            timeout (int): Maximum wait time in seconds.
            interval (int): Time interval between status checks.

        Returns:
            str: Final run status.

        Raises:
            SGException: If the run fails or times out.
        """
        try:
            logger.info(f"Waiting for run {run_id} to complete...")
            start_time = time.time()
            while time.time() - start_time < timeout:
                status = self.check_run_status(thread_id, run_id)
                if status == "completed":
                    logger.info("Run completed successfully.")
                    return status
                time.sleep(min(interval, timeout - (time.time() - start_time)))
            raise TimeoutError("Run did not complete in the allocated time.")
        except TimeoutError as e:
            logger.error(str(e))
            raise SGException(str(e), "WAIT_COMPLETION", error=e)
        except Exception as e:
            raise SGException(
                "Error while waiting for completion", "WAIT_COMPLETION", error=e
            )

    def check_response(self, thread_id):
        """
        Retrieve the assistant's response from the thread.

        Args:
            thread_id (str): The thread ID.

        Returns:
            str: The assistant's reply as plain text.

        Raises:
            SGException: On response formatting or retrieval error.
        """
        try:
            logger.info(f"Checking response for thread {thread_id}...")
            url = RI_OpenAI_Config.CHECK_RESPONSE.format(thread_id=thread_id)
            response = self._make_request("GET", url)
            return response["data"][0]["content"][0]["text"]["value"]
        except (KeyError, IndexError) as e:
            logger.error(f"Response parsing error: {e}")
            raise SGException("Unexpected response format", "CHECK_RESPONSE", error=e)
        except Exception as e:
            raise SGException(
                "Failed to check assistant response", "CHECK_RESPONSE", error=e
            )

    def get_call_assessment_response(self, call_purpose, complete_diarization):
        """
        Process a call assessment using OpenAI Assistant.

        Args:
            call_purpose (str): Purpose of the call (e.g., 'Risk Review Call').
            complete_diarization (str): Full call transcript text.

        Returns:
            dict: Parsed JSON response with call assessment.

        Raises:
            SGException: On any failure in the full assistant flow.
        """
        try:
            logger.info(f"Getting call assessment response for: {call_purpose}")
            assistant_id = RI_OpenAI_Config.ASSISTANT_ID.get(
                "RISK_REVIEW_CALL_QA"
                if call_purpose == "Risk Review Call"
                else "OTHERS_CALL_QA"
            )
            thread_id = self.create_thread()
            self.add_message_to_thread(thread_id, complete_diarization)
            run_id = self.run_assistant(thread_id, assistant_id)
            self.wait_for_completion(thread_id, run_id)
            raw_response = self.check_response(thread_id)
            logger.info("Call assessment completed successfully.")
            return json.loads(raw_response)
        except SGException as e:
            logger.error(
                f"SGException in call assessment: {e.message} (Scope: {e.scope})"
            )
            raise
        except Exception as e:
            raise SGException(
                "Failed to process call assessment response", "CALL_ASSESSMENT", error=e
            )
