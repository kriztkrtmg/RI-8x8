import sys
import logging

class SGException(Exception):
    '''Raise if anything is wrong '''
    def __init__(self, message, scope, *args, error=Exception):
        self.message = message
        self.scope = scope
        self.error = error
        super(SGException, self).__init__(message, scope, *args)

logging.basicConfig(stream=sys.stdout,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%d-%b-%y %H:%M:%S',
                    level=logging.INFO)
logger = logging.getLogger(__name__)
logger.info('Logger Setup Completed')