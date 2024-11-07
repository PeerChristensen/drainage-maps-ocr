


run_all: data_pipeline analysis_pipeline

setup:
	conda env create -f environment.yml

# --------------------------------------------
# DATA PIPELINE
# --------------------------------------------

download_files:
	python src/download_files.py

transform images:
	python src/transform_images.py

data_pipeline: download_files transform_images

# --------------------------------------------
# ANALYSIS PIPELINE
# --------------------------------------------

analyze_files:
	python src/analyze_files.py

create_shapefiles:
	python src/create_shapefiles.py

merge_shapefiles:
	python src/merge_shapefiles.py

analysis_pipeline: analyze_files create_shapefiles merge_shapefiles