import os
from configparser import RawConfigParser
from simple_salesforce import Salesforce


class SFConnectionClass(object):

    def __init__(self, sf_org):

        self.env = sf_org
        self.config_val = f"SF-{str(sf_org).upper()}"
        connector_dir = os.path.dirname(os.path.realpath(__file__))
        root_dir = os.path.dirname(os.path.realpath(connector_dir))
        config_file_path = os.path.join(root_dir, "Config", "creds_config.ini")
        self.config = RawConfigParser()
        self.config.read(config_file_path)

    def get_connection(self):
        username = self.config.get(self.config_val, "username")
        password = self.config.get(self.config_val, "password")
        security_token = self.config.get(self.config_val, "token")
        if self.env == "prod":
            return Salesforce(
                username=username, password=password, security_token=security_token
            )
        return Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain="test",
        )
