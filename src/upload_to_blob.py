import logging

from utils import upload_to_blob
   
logger=logging.getLogger('azure.core.pipeline.policies.http_logging_policy')

# set logging level warning
logger.setLevel(logging.WARNING)

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

        
if __name__ == "__main__":
    upload_to_blob()