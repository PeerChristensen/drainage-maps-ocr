import argparse
import logging
import os

from tqdm import tqdm

import config as cfg
from utils import analyze_images

logger = logging.getLogger('azure.core.pipeline.policies.http_logging_policy')

# set logging level warning
logger.setLevel(logging.WARNING)

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

# omit userwarnings in logging
logging.captureWarnings(True)

def analyze_transformation(transformation, folder):
    logging.info(f"Started analyzing images in {folder}")
    
    image_files = os.listdir(folder)
    image_file_paths = [os.path.join(folder, file) for file in image_files]
    
    for file in tqdm(image_file_paths):
        
        # check if the file has already been processed
        if os.path.exists(os.path.join(cfg.dataframes_folder, transformation, os.path.basename(file).replace('.tif', '.pkl'))):
            continue
        df = analyze_images(file)
        df['transformation'] = transformation
        df['file'] = os.path.basename(file)
        
        if not os.path.exists(os.path.join(cfg.dataframes_folder, transformation)):
            os.mkdir(os.path.join(cfg.dataframes_folder, transformation))
        
        df.to_pickle(os.path.join(cfg.dataframes_folder, transformation, os.path.basename(file).replace('.tif', '.pkl')))
    
    logging.info(f"Finished analyzing {transformation} images")

def main():
    parser = argparse.ArgumentParser(description='Analyze images with specified transformation.')
    parser.add_argument('transformation', type=str, help='The transformation type to analyze (e.g., original, grayscale, inverse_otsu_threshold, otsu_threshold, red_removed, background_removed)')
    args = parser.parse_args()
    
    transformation = args.transformation
    
    logging.basicConfig(level=logging.INFO)
    
    if transformation == 'original':
        analyze_transformation(transformation, cfg.orig_image_folder)
    elif transformation == 'grayscale':
        analyze_transformation(transformation, cfg.grayscale_folder)
    elif transformation == 'inverse_otsu_threshold':
        analyze_transformation(transformation, cfg.inverse_otsu_threshold_folder)
    elif transformation == 'otsu_threshold':
        analyze_transformation(transformation, cfg.otsu_threshold_folder)
    elif transformation == 'red_removed':
        analyze_transformation(transformation, cfg.red_removed_folder)
    elif transformation == 'background_removed':
        analyze_transformation(transformation, cfg.background_removed_folder)
    else:
        logging.error(f"Unknown transformation: {transformation}")

if __name__ == '__main__':
    main()
