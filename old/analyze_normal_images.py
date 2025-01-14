
from utils import extract_geospatial_data, analyze_images

import logging
import os
import config as cfg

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
    
    logging.info(f"Started analyzing images in {cfg.orig_image_folder}")
    
    image_files = os.listdir(cfg.orig_image_folder)
    
    # Get the full path of all files
    image_file_paths = [os.path.join(cfg.orig_image_folder, file) for file in image_files]
    
    # Analyze all images
    for file in tqdm(image_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'original'
        df['file'] = os.path.basename(file)
        # save dataframe as pickle in data/dataframes/transformation folder
        transformation = 'original'
        if not os.path.exists(os.path.join(cfg.dataframes_folder, transformation)):
            os.mkdir(os.path.join(cfg.dataframes_folder, transformation))   
        df.to_pickle(os.path.join(cfg.dataframes_folder, transformation, os.path.basename(file).replace('.tif', '.pkl')))
        
    
        
        
'''
    logging.info(f"Started analyzing images in {cfg.grayscale_folder}")
    
    grayscale_images = os.listdir(os.path.join(cfg.grayscale_folder))
    # Get the full path of all files
    grayscale_file_paths = [os.path.join(cfg.grayscale_folder, file) for file in grayscale_images]
    
    # Analyze all images
    dataframes = []
    for file in tqdm(grayscale_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'grayscale'
        df['file'] = os.path.basename(file)
        dataframes.append(df)
    
    logging.info(f"Finished analyzing grayscale images")
    
    logging.info(f"Started analyzing images in {cfg.inverse_otsu_threshold_folder}")
    
    inverse_otsu_images = os.listdir(os.path.join(cfg.inverse_otsu_threshold_folder))
    # Get the full path of all files
    inverse_otsu_file_paths = [os.path.join(cfg.inverse_otsu_threshold_folder, file) for file in inverse_otsu_images]
    
    # Analyze all images
    for file in tqdm(inverse_otsu_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'inverse_otsu_threshold'
        df['file'] = os.path.basename(file)
        dataframes.append(df)
    
    logging.info(f"Finished analyzing inverse otsu threshold images")
    
    logging.info(f"Started analyzing images in {cfg.otsu_threshold_folder}")
    
    otsu_images = os.listdir(os.path.join(cfg.otsu_threshold_folder))
    # Get the full path of all files
    otsu_file_paths = [os.path.join(cfg.otsu_threshold_folder, file) for file in otsu_images]
    
    # Analyze all images
    for file in tqdm(otsu_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'otsu_threshold'
        df['file'] = os.path.basename(file)
        dataframes.append(df)
        
    logging.info(f"Finished analyzing otsu threshold images")
    
    logging.info(f"Started analyzing images in {cfg.red_removed_folder}")
    
    red_removed_images = os.listdir(os.path.join(cfg.red_removed_folder))
    # Get the full path of all files
    red_removed_file_paths = [os.path.join(cfg.red_removed_folder, file) for file in red_removed_images]
    
    # Analyze all images
    for file in tqdm(red_removed_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'red_removed'
        df['file'] = os.path.basename(file)
        dataframes.append(df)
        
    logging.info(f"Finished analyzing red removed images")
    
    logging.info(f"Started analyzing images in {cfg.background_removed_folder}")
    
    background_removed_images = os.listdir(os.path.join(cfg.background_removed_folder))
    # Get the full path of all files
    background_removed_file_paths = [os.path.join(cfg.background_removed_folder, file) for file in background_removed_images]
    
    # Analyze all images
    for file in tqdm(background_removed_file_paths):
        df = analyze_images(file)
        df['transformation'] = 'background_removed'
        df['file'] = os.path.basename(file)
        dataframes.append(df)
        
    logging.info(f"Finished analyzing background removed images")
    
    #logging.info("Saving concatenated dataframe to csv")
    
    # Concatenate all dataframes
    df_concat = pd.concat(dataframes)
    
    # Save concatenated dataframe to csv folder
    #if not os.path.exists(cfg.csv_folder):
    #    os.mkdir(cfg.csv_folder)
    #df_concat.to_csv(os.path.join(cfg.csv_folder, 'ocr_output.csv'), index=False)    
    
    #logging.info("Finished saving concatenated dataframe to csv")
    
    logging.info("Started creating shapefiles for each tiff image")
    
    image_files = os.listdir(cfg.orig_image_folder)
    
    for file in tqdm(image_files):
        df_subset = df_concat[df_concat['file'] == file]
        extract_geospatial_data(df_subset, tiff=os.path.join(cfg.orig_image_folder, file))'''

if __name__ == '__main__':
    main()
    
    
    
    
