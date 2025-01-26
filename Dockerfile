FROM python:3.11
WORKDIR /app
COPY requirements.txt ebe_runner.py .
COPY Config/ Config/
COPY Connector/ Connector/
COPY Services/ Services/
RUN pip3 install --no-cache-dir -r requirements.txt
# CMD ["python3", "ebe_runner.py", "-env", "dev"]