import os
import base64
import requests
from configparser import ConfigParser
from datetime import datetime, timedelta, timezone
from Config.ebe_config import RI_EightByEight_Config as ebe_config


class EBETokenServiceClass:

    cached_token = None
    token_expiry = None

    def __init__(self):

        self.base_url = ebe_config.BASE_URL
        self.auth_endpoint = ebe_config.AUTH_ENDPOINT

        self.file_dir = os.path.dirname(os.path.realpath(__file__))
        self.root_dir = os.path.dirname(os.path.realpath(self.file_dir))
        self.config_file_path = os.path.join(
            self.root_dir, "Config", "creds_config.ini"
        )

        CONFIG = ConfigParser()
        CONFIG.read(self.config_file_path)
        self.config = CONFIG
        self.config = self.config["EBE"]
        self.username = self.config["username"]
        self.password = self.config["password"]

    def generate_basic_auth_header(self):
        creds = f"{self.username}:{self.password}"
        encoded_credentials = base64.b64encode(creds.encode("utf-8")).decode("utf-8")
        return f"Basic {encoded_credentials}"

    def generate_token(self):
        fullurl = f"{self.base_url}/{self.auth_endpoint}"
        headers = {
            "Authorization": self.generate_basic_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded",
        }
        body = {"grant_type": "client_credentials"}
        response = requests.post(fullurl, headers=headers, data=body)
        if response.status_code == 200:
            token_data = response.json()
            token = token_data.get("access_token")
            expires_in = token_data.get("expires_in")
            expires_in = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))
            return token, expires_in
        else:
            raise Exception(f"Failed to generate token: {response.text}")

    def get_ebe_token(self):
        """Get the token from the server.
        Mimics the token as a cached token

        Returns:
            str: authentication token
        """
        if (
            EBETokenServiceClass.cached_token is None
            or datetime.now(timezone.utc) >= EBETokenServiceClass.token_expiry
        ):
            token, expiry = self.generate_token()
            EBETokenServiceClass.cached_token = token
            EBETokenServiceClass.token_expiry = expiry
        return EBETokenServiceClass.cached_token
