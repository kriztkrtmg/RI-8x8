import json
import os
import subprocess
import sys

# Set writable directory for Lambda
# AWS_LAMBDA_FUNCTION_NAME - Automatically set by AWS Lambda
if os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
    # Running in Lambda - use /tmp directory
    os.environ['TEMP_DOWNLOAD_DIR'] = '/tmp'
    os.makedirs('/tmp', exist_ok=True)
else:
    # Running locally - use current directory
    os.environ['TEMP_DOWNLOAD_DIR'] = './temp'
    os.makedirs('./temp', exist_ok=True)

def lambda_handler(event, context):
    """
    Simple Lambda handler that just calls your existing ebe_runner.py script
    
    Expected event structure:
    {
        "process": "ebe" or "openai",
        "environment": "dev", "qa", or "prod",
        "startDate": "2024-01-01 00:00:00" (optional),
        "finishDate": "2024-01-01 23:59:59" (optional)
    }
    """
    
    try:
        # Get parameters from event or environment variables
        sync_process = event.get('process', os.environ.get('PROCESS_ARG', 'ebe'))
        env = event.get('environment', os.environ.get('ENV_ARG', 'dev'))
        start_date = event.get('startDate')
        finish_date = event.get('finishDate')
        
        # Build command arguments for ebe_runner.py (same as your current usage)
        cmd = [sys.executable, 'ebe_runner.py', '-env', env, '-p', sync_process]
        
        # Add optional date parameters
        if start_date:
            cmd.extend(['-s', start_date])
        if finish_date:
            cmd.extend(['-f', finish_date])
        
        print(f"Executing command: {' '.join(cmd)}")
        # Run your existing ebe_runner.py script (no changes needed!)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=14*60  # 14 minutes timeout (1 minute buffer for Lambda)
        )
        
        # Check if the process succeeded
        if result.returncode == 0:
            print("ebe_runner.py completed successfully")
            print("STDOUT:", result.stdout)
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': f'{sync_process} process completed successfully',
                    'environment': env,
                    'output': result.stdout
                })
            }
        else:
            print("ebe_runner.py failed")
            print("STDERR:", result.stderr)
            
            return {
                'statusCode': 500,
                'body': json.dumps({
                    'error': f'{sync_process} process failed',
                    'environment': env,
                    'stderr': result.stderr,
                    'stdout': result.stdout
                })
            }
            
    except subprocess.TimeoutExpired:
        return {
            'statusCode': 408,
            'body': json.dumps({
                'error': 'Process timed out (14 minutes)',
                'message': 'Consider processing smaller batches'
            })
        }
        
    except Exception as e:
        print(f"Lambda handler failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'process': sync_process,
                'environment': env
            })
        }