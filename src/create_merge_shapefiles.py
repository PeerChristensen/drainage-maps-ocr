import os
import logging
import logging.config
import pandas as pd
import geopandas as gpd
import pickle
from tqdm import tqdm

import config as cfg
from utils import extract_geospatial_data

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

# logging omit repeated userwarnings and runtimewarnings
logging.captureWarnings(True)

# suppress warnings
import warnings
warnings.filterwarnings("ignore")

def main():
    logging.basicConfig(level=logging.INFO)

    logging.info("Started creating shapefile")

    if not os.path.exists(cfg.shp_folder):
        os.mkdir(cfg.shp_folder)
        
    dataframe_folders = os.listdir(cfg.dataframes_folder)
    all_gdfs = []
    
    tiff_files = [file.split('.')[0] for file in  os.listdir(cfg.orig_image_folder)]
    dataframes = [file + '.pkl' for file in tiff_files]
    
    for file in tqdm(dataframes):
        image_level_gdfs = []
        for folder in dataframe_folders:
            if file in os.listdir(os.path.join(cfg.dataframes_folder, folder)):
                df = pickle.load(open(os.path.join(cfg.dataframes_folder, folder, file), 'rb'))
                tiff = os.path.join(cfg.orig_image_folder, file.split('.')[0] + '.tif')
                gdf = extract_geospatial_data(df=df, transformation=folder, tiff=tiff)
                image_level_gdfs.append(gdf)
                all_gdfs.append(gdf)
        image_gdf = pd.concat(image_level_gdfs)
        image_gdf.to_file(os.path.join(cfg.shp_folder, "images", file.split('.')[0] + '.shp'))
    logging.info("Finished creating shapefiles for individual images")
                

    logging.info("Merging geodataframes")
    merged_gdf = pd.concat(all_gdfs)
    merged_gdf.to_file(os.path.join(cfg.shp_folder, 'merged.shp'))
    logging.info("Finished creating merged shapefile")
    
if __name__ == '__main__':
    main()