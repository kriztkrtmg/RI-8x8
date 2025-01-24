

import argparse
import pandas as pd

from Services.ebeIntegrationService import EightByEightIntegration

parser = argparse.ArgumentParser(description='8x8 integration with OpenAI models')
parser.add_argument('--environment', '-env', default='dev')
parser.add_argument('--startDate', '-s', default='2024-10-08T00:00:00.000Z')
parser.add_argument('--finishDate', '-f', default='2024-10-08T23:59:59.999Z')

args = parser.parse_args()
startDt, finishDt, env = args.startDate, args.finishDate, args.environment

if __name__ == '__main__':
    
    integration = EightByEightIntegration(
        env=env,
        start_date=startDt,
        finish_date=finishDt
    )

    metadata_df = integration.run()

    # Insert the metaData into Salesforce
    result_df = integration.metadata_class.insert_metadata(metadata_df)
    # result_df.to_csv('InsertedData.csv', index=False)
    # result_df = pd.read_csv('InsertedData.csv', dtype=str)

    
