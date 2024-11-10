import os
import logging
import logging.config
import pandas as pd
import geopandas as gpd

import config as cfg
from utils import extract_geospatial_data

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))

def main():
    logging.basicConfig(level=logging.INFO)

    logging.info("Started creating shapefile")

    #df = pd.read_csv(os.path.join(cfg.csv_folder, 'ocr_output.csv'))
    gdf = gpd.read_file(os.path.join(cfg.csv_folder, 'ocr_output.csv'))
    
    extract_geospatial_data(gdf)

    logging.info("Finished creating shapefile")
    
if __name__ == '__main__':
    main()