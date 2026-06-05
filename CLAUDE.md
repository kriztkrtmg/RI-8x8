# CLAUDE.md — project-8x8

AI-assistant guidance for this repository. Keep in sync when the stack changes.

---

## What this repo does

Pulls call-centre data from the **8x8** contact-centre platform (Contact Center API + Work API), syncs `Call_Log__c` records into Salesforce, then runs an OpenAI transcription/analysis pipeline on the recordings. Deployed as an AWS Lambda function, triggered on a 15-minute cron via GitHub Actions.

---

## Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.11 |
| Packaging | `requirements.txt`, Docker (`public.ecr.aws/lambda/python:3.11`) |
| External APIs | 8x8 Analytics API, 8x8 Work API, 8x8 Storage API, OpenAI API |
| Salesforce | `simple-salesforce` — upserts to `Call_Log__c` |
| Infra | AWS Lambda + ECR; GitHub Actions for CI/CD |
| Data | `pandas` DataFrames as internal row transport |

No ORM, no web framework, no test framework currently present.

---

## Entry points

- `ebe_runner.py` — CLI entry point; parses args, dispatches to `EightByEightIntegration` or `AIServiceClass`.
- `lambda_handler.py` — Lambda entry point; shells out to `ebe_runner.py` via `subprocess`.

---

## Key modules

| Path | Role |
|---|---|
| `Services/ebeIntegrationService.py` | Top-level orchestrator for the `ebe` process |
| `Services/aiService.py` | Top-level orchestrator for the `openai` process |
| `Services/ebeRecordingService.py` | Async fetching of recording objects (semaphore = 10) |
| `Connector/salesforce_connector.py` | Reads `Config/creds_config.ini`, returns `Salesforce` connection |
| `Config/ebe_config.py` | 8x8 endpoints, field mappings, filter queries |
| `Config/openai_config.py` | All OpenAI prompts and assistant IDs |
| `Config/agentMap.json` | 8x8 agent-ID-to-name map |
| `util/config.py` | Shared `logger` and `SGException` |

---

## Coding conventions in this repo

- No type hints yet — add them on any new or substantially modified function.
- `logger` from `util.config` is the only logging mechanism; do not use `print` except in Lambda handler diagnostics.
- Credentials are read at runtime from `Config/creds_config.ini` via `RawConfigParser`. Never hardcode or log credentials.
- Async is used only in `EBERecordingServiceClass`; use `asyncio.gather` + `asyncio.Semaphore` for any new concurrent I/O.
- DataFrame column names mirror Salesforce field API names (`Channel_Id__c`, etc.) — preserve this convention.

---

## Credentials and secrets

- `Config/creds_config.ini` holds all runtime credentials; it is `.gitignore`d (`*.ini`).
- Template is `Config/creds_config.txt` — sections: `SF-PROD`, `SF-DEV`, `SF-QA`, `EBE`, `WORK-API`, `OPENAI`.
- GitHub Actions secrets supply values during CI builds via `util/bitbucket-script.sh`.
- Never log or print credential values.

---

## Common tasks

**Add a new 8x8 field to the sync**
1. Add the field name to `INTERACTION_METRICS` or `WORK_INTERACTION_METRICS` in `Config/ebe_config.py`.
2. Add the mapping in `KEY_MAPPING` or `WORK_KEY_MAPPING`.
3. Verify the Salesforce field exists on `Call_Log__c` before deploying.

**Change the schedule interval**
Edit the `cron` expression in `.github/workflows/schedule-run.yml`. All times are UTC.

**Add a new OpenAI prompt**
Add a class attribute to `RI_OpenAI_Config` in `Config/openai_config.py`. Do not put prompt text inline in service classes.

**Rebuild and deploy the Lambda image manually**
Trigger `.github/workflows/docker-build-update-lambda.yml` via `workflow_dispatch`.

---

## What to avoid

- Do not add a web server or HTTP framework — this is a batch Lambda, not an API service.
- Do not commit `Config/creds_config.ini` or any file containing real credentials.
- Do not introduce new `print()` statements outside `lambda_handler.py`.
- Do not block the event loop: any new I/O inside async code must use `await` or `run_in_executor`.
