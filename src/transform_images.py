# import all image transformation functions
from utils import (remove_background, 
                   remove_red_colours, 
                   otsu_thresholding, 
                   inverse_otsu_thresholding,
                   grayscale)
import logging
import os

from tqdm import tqdm

import config as cfg

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

def transform_images():
    logging.basicConfig(level=logging.INFO)
    logging.info("Started transforming images")
    
    files = os.listdir(os.path.join(cfg.orig_image_folder))
    # Get the full path of all files
    file_paths = [os.path.join(cfg.orig_image_folder, file) for file in files]
    
    # Remove background from all images
    logging.info("Removing background from images")
    [remove_background(file) for file in tqdm(file_paths)]
    
    # Remove red colours from all images
    logging.info("Removing red colours from images")
    [remove_red_colours(file) for file in tqdm(file_paths)]
    
    # Apply Otsu thresholding to all images
    logging.info("Applying Otsu thresholding to images")
    [otsu_thresholding(file) for file in tqdm(file_paths)]
    
    # Apply inverse Otsu thresholding to all images
    logging.info("Applying inverse Otsu thresholding to images")
    [inverse_otsu_thresholding(file) for file in tqdm(file_paths)]
    
    # apply grayscaling to all images
    logging.info("Applying grayscaling to images")
    [grayscale(file) for file in tqdm(file_paths)]
    logging.info("Finished transforming images")
    
def main():
    transform_images()
    
if __name__ == '__main__':
    main()
                   