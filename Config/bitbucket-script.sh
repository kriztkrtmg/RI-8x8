#!/bin/bash

run_script() {
    mkdir -p ebesync/{Config,Connector,Services}
    cp -rf Config/agentMap.json ebesync/Config/
    cp -rf Config/ebe_config.py ebesync/Config/
    cp -rf Connector/*.py ebesync/Connector/
    cp -rf Services/*.py ebesync/Services/
    cp -rf ebe_runner.py ebesync/
    cp -rf requirements.txt ebesync/
    cp -rf Dockerfile ebesync/
    echo "[SF-PROD]" > ebesync/Config/config.ini
    echo "password = ${SF_PWD_PROD}" >> ebesync/Config/config.ini
    echo "username = ${SF_UN_PROD}" >> ebesync/Config/config.ini
    echo "token = ${SF_TKN_PROD}" >> ebesync/Config/config.ini
    echo "[SF-DEV]" >> ebesync/Config/config.ini
    echo "username = ${SF_UN_DEV}" >> ebesync/Config/config.ini
    echo "password = ${SF_PWD_DEV}" >> ebesync/Config/config.ini
    echo "token = ${SF_TKN_DEV}" >> ebesync/Config/config.ini
    echo "[EBE]" >> ebesync/Config/config.ini
    echo "username = ${EBE_UN}" >> ebesync/Config/config.ini
    echo "password = ${EBE_PWD}" >> ebesync/Config/config.ini
}