
from utils import analyze_images

import logging
import os
import config as cfg

import pandas as pd

from tqdm import tqdm

logger=logging.getLogger('azure.core.pipeline.policies.http_logging_policy')

# set logging level warning
logger.setLevel(logging.WARNING)

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

# omit userwarnings in logging
logging.captureWarnings(True)


def main():
    logging.basicConfig(level=logging.INFO)
    
    logging.info(f"Started analyzing images in {cfg.grayscale_folder}")
    
    grayscale_images = os.listdir(cfg.grayscale_folder)
    
    # Get the full path of all files
    grayscale_file_paths = [os.path.join(cfg.grayscale_folder, file) for file in grayscale_images]
    
    # Analyze all images
    for file in tqdm(grayscale_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'grayscale'
        df['file'] = os.path.basename(file)
        # save dataframe as pickle in data/dataframes/transformation folder
        transformation = "grayscale"
        if not os.path.exists(os.path.join(cfg.dataframes_folder, transformation)):
            os.mkdir(os.path.join(cfg.dataframes_folder, transformation))   
        df.to_pickle(os.path.join(cfg.dataframes_folder, transformation, os.path.basename(file).replace('.tif', '.pkl')))
        

if __name__ == '__main__':
    main()
    
    
    
    
