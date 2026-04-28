# project-8x8

Integration service that pulls call-centre data from the **8x8** contact-centre platform and syncs it into Salesforce, then runs an OpenAI-powered transcription and analysis pipeline on the recorded calls.

"8x8" in the project name refers directly to [8x8, Inc.](https://www.8x8.com/) — the cloud communications provider whose Analytics and Work APIs are the primary data source for this service.

---

## What it does

| Process | Description |
|---|---|
| `ebe` | Fetches interaction records (Contact Center + Work API) and CSAT survey data from 8x8, maps them to `Call_Log__c` objects, and upserts them into Salesforce. |
| `openai` | Retrieves call recordings from 8x8 storage, transcribes and diarizes them via OpenAI, then writes summaries, sentiment, call reason, and resolution back to Salesforce. |

Both processes run as an **AWS Lambda** function (`lambda_handler.lambda_handler`) invoked by GitHub Actions on a **15-minute schedule**.

---

## Architecture

```
GitHub Actions (cron: */15 * * * *)
    └── AWS Lambda (Python 3.11, Docker image on ECR)
            ├── ebe_runner.py  ──►  8x8 Analytics API  ──►  Salesforce Call_Log__c
            └── ebe_runner.py  ──►  8x8 Storage API    ──►  OpenAI  ──►  Salesforce
```

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.11 |
| Docker | 20+ (for Lambda image builds) |
| AWS CLI v2 | any recent |
| AWS ECR repository | configured in repo vars |
| Salesforce connected app | credentials in `Config/creds_config.ini` (see below) |

Python dependencies are pinned in `requirements.txt`:

- `pandas 2.2`, `httpx 0.27`, `boto3 1.34`, `requests 2.31`
- `simple-salesforce 1.12.5`, `openai 1.59`

---

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `Config/creds_config.ini` (template: `Config/creds_config.txt`):

```ini
[SF-PROD]
username=
password=
token=

[SF-DEV]
username=
password=
token=

[EBE]
username=
password=

[WORK-API]
api_key=
username=
password=

[OPENAI]
api_key=
```

> `*.ini` is listed in `.gitignore` — never commit credentials.

---

## Running locally

```bash
# Sync 8x8 interactions → Salesforce (last 18 hours, dev environment)
python ebe_runner.py -env dev -p ebe

# Run OpenAI transcription pipeline (dev, custom date range)
python ebe_runner.py -env dev -p openai \
  -s "2024-01-01 00:00:00" \
  -f "2024-01-01 23:59:59"
```

CLI arguments:

| Flag | Default | Description |
|---|---|---|
| `-env` | `dev` | Environment: `dev`, `qa`, `prod` |
| `-p` | — | Process: `ebe` or `openai` |
| `-s` | 18 h ago | Start datetime `YYYY-MM-DD HH:MM:SS` |
| `-f` | now | Finish datetime `YYYY-MM-DD HH:MM:SS` |

---

## Docker / Lambda image

```bash
# Build Lambda-compatible image
docker build -t project-ebe-sync-prod:lambda-sync-ebe-openai-image .

# Test locally with Lambda RIE
docker run -p 9000:8080 project-ebe-sync-prod:lambda-sync-ebe-openai-image
curl -XPOST http://localhost:9000/2015-03-31/functions/function/invocations \
  -d '{"process":"ebe","environment":"dev"}'
```

Image base: `public.ecr.aws/lambda/python:3.11`. Lambda timeout is configured to **14 minutes** (1-minute buffer before the 15-minute schedule fires again).

---

## CI / CD

| Workflow | Trigger | What it does |
|---|---|---|
| `schedule-run.yml` | cron `*/15 * * * *` + manual | Invokes Lambda for `ebe` then `openai` |
| `deploy-master.yml` | push to `master` | Builds Docker image, pushes to ECR, updates Lambda |
| `docker-build-update-lambda.yml` | manual | On-demand image rebuild |

All secrets (`SF_PWD_*`, `EBE_PWD`, `OPENAI_API_KEY`, `WORK_API_KEY`, AWS keys) are stored as GitHub Actions secrets — never in source.

---

## Project layout

```
project-8x8/
├── ebe_runner.py            # CLI entry point
├── lambda_handler.py        # AWS Lambda entry point
├── requirements.txt
├── Dockerfile
├── Config/
│   ├── ebe_config.py        # 8x8 API endpoints & field mappings
│   ├── openai_config.py     # OpenAI prompts & assistant IDs
│   ├── agentMap.json        # 8x8 agent ID → name mapping
│   └── creds_config.txt     # Credential template (not the real .ini)
├── Connector/
│   └── salesforce_connector.py
├── Services/
│   ├── ebeIntegrationService.py   # Orchestrator
│   ├── ebeInteractionService.py
│   ├── ebeWorkInteractionService.py
│   ├── ebeSurveyService.py
│   ├── ebeRecordingService.py
│   ├── ebeMetadataService.py
│   ├── ebeAnalyticsIdService.py
│   ├── ebeTokenService.py
│   ├── ebeWorkTokenService.py
│   ├── ebeContentService.py
│   ├── aiService.py
│   ├── openAIService.py
│   └── openAIAgentService.py
└── util/
    └── config.py            # Logger + SGException
```

---

## Tests

No automated test suite exists yet. TBD.

---

## Environment variables (Lambda)

| Variable | Source | Description |
|---|---|---|
| `PROCESS_ARG` | Lambda event or env | `ebe` or `openai` |
| `ENV_ARG` | Lambda event or env | `dev`, `qa`, `prod` |
