FROM python:3.11
WORKDIR /app
COPY requirements.txt ebe_runner.py .
COPY Config/ Config/
COPY Connector/ Connector/
COPY Services/ Services/
RUN pip3 install --no-cache-dir -r requirements.txt

# ARG CMD_VALUE
# CMD $CMD_VALUE["sh", "-c", "exec $CMD_VALUE"]
CMD ["python3", "ebe_runner.py", "-env", "dev"]
# - docker build --build-arg CMD_VALUE="python3 ebe_runner.py -env dev" -t project-ebe-sync-prod:ebe-sync-image-prod ebesync/