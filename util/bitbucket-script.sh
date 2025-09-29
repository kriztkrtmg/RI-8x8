#!/bin/bash

run_script() {
    mkdir -p ebesync/{Config,Connector,Services,util}
    cp -rf Config/agentMap.json ebesync/Config/
    cp -rf Config/ebe_config.py ebesync/Config/
    cp -rf Config/openai_config.py ebesync/Config/
    cp -rf Connector/*.py ebesync/Connector/
    cp -rf Services/*.py ebesync/Services/
    cp -rf util/*.py ebesync/util/
    cp -rf ebe_runner.py ebesync/
    cp -rf lambda_handler.py ebesync/
    cp -rf requirements.txt ebesync/
    cp -rf Dockerfile ebesync/
    echo "[SF-PROD]" > ebesync/Config/creds_config.ini
    echo "password = ${SF_PWD_PROD}" >> ebesync/Config/creds_config.ini
    echo "username = ${SF_UN_PROD}" >> ebesync/Config/creds_config.ini
    echo "token = ${SF_TKN_PROD}" >> ebesync/Config/creds_config.ini
    echo "[SF-DEV]" >> ebesync/Config/creds_config.ini
    echo "username = ${SF_UN_DEV}" >> ebesync/Config/creds_config.ini
    echo "password = ${SF_PWD_DEV}" >> ebesync/Config/creds_config.ini
    echo "token = ${SF_TKN_DEV}" >> ebesync/Config/creds_config.ini
    echo "[EBE]" >> ebesync/Config/creds_config.ini
    echo "username = ${EBE_UN}" >> ebesync/Config/creds_config.ini
    echo "password = ${EBE_PWD}" >> ebesync/Config/creds_config.ini
    echo "[OPENAI]" >> ebesync/Config/creds_config.ini
    echo "api_key = ${OPENAI_API_KEY}" >> ebesync/Config/creds_config.ini
    echo "[WORK-API]" >> ebesync/Config/creds_config.ini
    echo "api_key = ${WORK_API_KEY}" >> ebesync/Config/creds_config.ini
    echo "username = ${WORK_API_USERNAME}" >> ebesync/Config/creds_config.ini
    echo "password = ${WORK_API_PASSWORD}" >> ebesync/Config/creds_config.ini
}
