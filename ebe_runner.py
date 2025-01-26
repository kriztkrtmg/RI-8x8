

import argparse
import pandas as pd
from datetime import datetime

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

startDt = startDt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
finishDt = finishDt.strftime("%Y-%m-%dT%H:%M:%S.999Z")

if __name__ == '__main__':
    print(f"Start DateTime: {startDt}")
    print(f"Finish DateTime: {finishDt}")
    
    if sync_process == "ebe":
        integration = EightByEightIntegration(
            env=env,
            start_date=startDt,
            finish_date=finishDt
        )
        metadata_df = integration.run()
        print(metadata_df)
        # Insert the metaData into Salesforce
        # result_df = integration.metadata_class.insert_metadata(metadata_df)
        # result_df.to_csv('InsertedData.csv', index=False)
        # result_df = pd.read_csv('InsertedData.csv', dtype=str)
        
    if sync_process == "openai":
        print("This is the process for openai sync.")
    
    
    
    

    
