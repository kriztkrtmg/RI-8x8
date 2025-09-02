import argparse
from datetime import datetime, timedelta
from util.config import logger

from Services.ebeIntegrationService import EightByEightIntegration
from Services.aiService import AIServiceClass

parser = argparse.ArgumentParser(description="8x8 integration with OpenAI models")
parser.add_argument(
    "--environment", "-env", default="dev", choices=["dev", "qa", "prod"]
)
parser.add_argument(
    "--startDate", "-s", help='Start date in "YYYY-MM-DD HH:MM:SS" format.'
)
parser.add_argument(
    "--finishDate", "-f", help='Start date in "YYYY-MM-DD HH:MM:SS" format.'
)
parser.add_argument(
    "--process", "-p", help="Process Definition", choices=["ebe", "openai"]
)

args = parser.parse_args()
env = args.environment
sync_process = args.process

if args.finishDate:
    finishDt = datetime.strptime(args.finishDate, "%Y-%m-%d %H:%M:%S")
else:
    finishDt = datetime.now()

if args.startDate:
    startDt = datetime.strptime(args.startDate, "%Y-%m-%d %H:%M:%S")
else:
    startDt = (finishDt - timedelta(hours=18)).replace(
        minute=0, second=0, microsecond=0
    )

startDtForSurvey = startDt - timedelta(days=1)
startDtForSurvey = startDtForSurvey.strftime("%Y-%m-%dT%H:%M:%S.000Z")
startDt = startDt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
finishDt = finishDt.strftime("%Y-%m-%dT%H:%M:%S.999Z")

if __name__ == "__main__":

    logger.info(f"Start Time of Interaction : {startDt}")
    logger.info(f"Start Time of Survey : {startDtForSurvey}")
    logger.info(f"Finish Time of Interaction & Survey : {finishDt}")

    if sync_process == "ebe":
        logger.info(f"Processing Interaction & Survey details with both Contact Center and Work APIs...")
        integration = EightByEightIntegration(
            env=env,
            start_date=startDt,
            finish_date=finishDt,
            start_date_for_Survey=startDtForSurvey,
        )
        integration.run(include_work_api=True)
        logger.info(f"Interaction & Survey process completed...")

    if sync_process == "openai":
        logger.info(f"Processing OpenAI Services...")
        aiService = AIServiceClass(
            env=env,
            start_date=startDt,
            finish_date=finishDt,
        )
        aiService.run()
        logger.info(f" OpenAI Services Completed...")
