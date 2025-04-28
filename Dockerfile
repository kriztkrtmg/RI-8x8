FROM python:3.11
WORKDIR /app
COPY requirements.txt ebe_runner.py .
COPY Config/ Config/
COPY Connector/ Connector/
COPY Services/ Services/
COPY util/config.py util/
RUN pip3 install --no-cache-dir -r requirements.txt

ARG PROCESS_ARG
ARG ENV_ARG

ENV PROCESS_ARG=${PROCESS_ARG}
ENV ENV_ARG=${ENV_ARG}

CMD sh -c "python3 ebe_runner.py -env \"$ENV_ARG\" -p \"$PROCESS_ARG\""
