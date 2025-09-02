import os
import requests
from configparser import ConfigParser
from Config.ebe_config import RI_EightByEight_Config
from util.config import logger


class EBEWorkTokenServiceClass:
    def __init__(self):
        self.auth_endpoint = f"{RI_EightByEight_Config.BASE_URL}/{RI_EightByEight_Config.WORK_AUTH_ENDPOINT}"

        # Read credentials from config file
        self.file_dir = os.path.dirname(os.path.realpath(__file__))
        self.root_dir = os.path.dirname(os.path.realpath(self.file_dir))
        self.config_file_path = os.path.join(
            self.root_dir, "Config", "creds_config.ini"
        )

        CONFIG = ConfigParser()
        CONFIG.read(self.config_file_path)
        self.config = CONFIG["WORK-API"]
        self.api_key = self.config["api_key"]
        self.username = self.config["username"]
        self.password = self.config["password"]

    def get_work_token(self):
        """
        Get access token for Work API using username/password authentication
        """
        try:
            headers = {
                "8x8-apikey": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }

            data = {"username": self.username, "password": self.password}

            response = requests.post(self.auth_endpoint, headers=headers, data=data)

            if response.status_code == 200:
                token_data = response.json()
                if "access_token" in token_data and "expires_in" in token_data:
                    logger.info("Work API token generated successfully")
                    return token_data["access_token"]
                else:
                    raise Exception(RI_EightByEight_Config.TOKEN_VALIDATE_EXCEPTION)
            else:
                raise Exception(
                    f"Failed to get Work API token. Status: {response.status_code} - {response.text}"
                )

        except Exception as e:
            logger.error(f"Error generating Work API token: {str(e)}")
            raise e
