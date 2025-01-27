

import argparse
from datetime import datetime, timedelta

from Services.ebeIntegrationService import EightByEightIntegration

parser = argparse.ArgumentParser(description='8x8 integration with OpenAI models')
parser.add_argument('--environment', '-env', default='dev')
parser.add_argument('--startDate', '-s', help='Start date in "YYYY-MM-DD HH:MM:SS" format.')
parser.add_argument('--finishDate', '-f', help='Start date in "YYYY-MM-DD HH:MM:SS" format.')
parser.add_argument('--process', '-p', help='Process Definition', choices=['ebe', 'openai'])

args = parser.parse_args()
env = args.environment
sync_process = args.process

if args.startDate:
    startDt = datetime.strptime(args.startDate, "%Y-%m-%d %H:%M:%S")
else:
    startDt = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

if args.finishDate:
    finishDt = datetime.strptime(args.finishDate, "%Y-%m-%d %H:%M:%S")
else:
    finishDt = datetime.now()

startDtForSurvey = startDt - timedelta(days=2)
startDtForSurvey = startDtForSurvey.strftime("%Y-%m-%dT%H:%M:%S.000Z")
startDt = startDt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
finishDt = finishDt.strftime("%Y-%m-%dT%H:%M:%S.999Z")

if __name__ == '__main__':

    if sync_process == "ebe":
        integration = EightByEightIntegration(
            env=env,
            start_date=startDt,
            finish_date=finishDt,
            start_date_for_Survey=startDtForSurvey
            
        )
        integration.run()
        
    if sync_process == "openai":
        print("This is the process for openai sync.")
    
    
    
    

    
