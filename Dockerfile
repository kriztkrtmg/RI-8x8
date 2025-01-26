FROM python:3.11
WORKDIR /app
COPY requirements.txt ebe_runner.py .
COPY Config/ Config/
COPY Connector/ Connector/
COPY Services/ Services/
RUN pip3 install --no-cache-dir -r requirements.txt

ARG PROCESS_ARG
ENV PROCESS_ARG=${PROCESS_ARG}
CMD sh -c "python3 ebe_runner.py -env dev -p \"$PROCESS_ARG\""
# CMD ["sh", "-c", "python3 ebe_runner.py -env $PROCESS_ARG]
# - docker build --build-arg CMD_VALUE="python3 ebe_runner.py -env dev" -t project-ebe-sync-prod:ebe-sync-image-prod ebesync/