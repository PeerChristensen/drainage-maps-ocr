# Georeferencing drainage maps

## Getting started

1. Create and activate a conda environment using `environment.yml` before running the notebooks.
2. Create a `.env` file with the following variables.
    - FORM_RECOGNIZER_ENDPOINT 
    - FORM_RECOGNIZER_KEY
    - BLOB_CONNECTION_STRING

These are needed to access and use the **drainagemaps-docintel** (document intelligence) and **pladsdevsa** (storage account) are found in the Azure portal within the **pla-datascience-dev-rg** resource group.

## Notebooks

`get_data_from_maps.ipynb` can be used to explore a subset of the maps and extract information from text.
`create_complete_dataset.ipynb` can be used to generate a complete dataset.
`lines_in_image.ipynb` can be used to remove noise in images and make make lines clearer.

## Extracted information
The following information is extracted from images of maps and path names:
- name (path including field owner)
- cvr
- scale ratios
- persons
- organisations/company names
- locations
- other (misc)
