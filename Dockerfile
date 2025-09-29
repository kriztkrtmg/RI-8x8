
# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------
# ECS-Compatible
# FROM python:3.11
# WORKDIR /app
# COPY requirements.txt ebe_runner.py .
# COPY Config/ Config/
# COPY Connector/ Connector/
# COPY Services/ Services/
# COPY util/config.py util/
# RUN pip3 install --no-cache-dir -r requirements.txt

# ARG PROCESS_ARG
# ARG ENV_ARG

# ENV PROCESS_ARG=${PROCESS_ARG}
# ENV ENV_ARG=${ENV_ARG}

# CMD sh -c "python3 ebe_runner.py -env \"$ENV_ARG\" -p \"$PROCESS_ARG\""

# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------
# Lambda-compatible
FROM public.ecr.aws/lambda/python:3.11

# LAMBDA_TASK_ROOT is automatically set by AWS Lambda runtime to /var/task
# This is the read-only directory where Lambda expects your function code to be located
# No need to define it manually - it's provided automatically by the Lambda environment
# At runtime: LAMBDA_TASK_ROOT=/var/task (read-only)
# For writable storage, Lambda provides /tmp/ directory (up to 512MB)

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY ebe_runner.py ${LAMBDA_TASK_ROOT}/
COPY Config/ ${LAMBDA_TASK_ROOT}/Config/
COPY Connector/ ${LAMBDA_TASK_ROOT}/Connector/
COPY Services/ ${LAMBDA_TASK_ROOT}/Services/
COPY util/config.py ${LAMBDA_TASK_ROOT}/util/

COPY lambda_handler.py ${LAMBDA_TASK_ROOT}/

# No build args needed - everything comes from Lambda events

# Set the Lambda handler
CMD ["lambda_handler.lambda_handler"]
# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------
# ------------------------------------------------------------------------------------------------------------------------