# import all functions from src/utils.py

from utils import list_imagefiles_in_blob, download_imagefile_from_blob
import logging

import logging.config
logging.config.dictConfig({
    'version': 1,
    'disable_existing_loggers': True,
})

logger=logging.getLogger('azure.core.pipeline.policies.http_logging_policy')

# set logging level warning
logger.setLevel(logging.WARNING)

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

def main():
    logging.basicConfig(level=logging.INFO)
    logging.info("Started listing files in blob")
    # List all image files in the blob
    files = list_imagefiles_in_blob()
    logging.info(f"Finished listing {len(files)} files in blob")
    
    logging.info("Started downloading files from blob")
    download_imagefile_from_blob(files)
    logging.info("Finished downloading files from blob")
    
if __name__ == '__main__':
   main()

