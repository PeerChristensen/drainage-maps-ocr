

run_all: data_pipeline analysis_pipeline

setup:
	conda env create -f environment.yml
	mkdir data
	mkdir data/dataframes
	mkdir data/shp
	mkdir images

# --------------------------------------------
# DATA PIPELINE
# --------------------------------------------

download_files:
	python src/download_files.py

transform_images:
	python src/transform_images.py

data_pipeline: download_files transform_images

# --------------------------------------------
# ANALYSIS PIPELINES
# --------------------------------------------

normal_images:
	python src/analyze_images.py original

grayscale_images:
	python src/analyze_images.py grayscale

inverse_otsu_images:
	python src/analyze_images.py inverse_otsu_threshold

otsu_images:
	python src/analyze_images.py otsu_threshold

red_removed:
	python src/analyze_images.py red_removed

background_removed:
	python src/analyze_images.py background_removed

analyze_images: normal_images grayscale_images inverse_otsu_images otsu_images analyze_red_removed background_removed

create_merge_shapefiles:
	python src/create_merge_shapefiles.py

analysis_pipeline: analyze_images create_shapefile

upload_to_blob:
	python src/upload_to_blob.py

