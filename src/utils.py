import os
import re
import logging

import cv2
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio as rio
from PIL import Image
from shapely.geometry import Point
from tqdm import tqdm

from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.storage.blob import BlobServiceClient

import config as cfg

logger=logging.getLogger('azure.core.pipeline.policies.http_logging_policy')

# set logging level warning
logger.setLevel(logging.WARNING)

# make logging info text blue
logging.addLevelName(logging.INFO, "\033[1;34m%s\033[1;0m" % logging.getLevelName(logging.INFO))


# get_files function ----------------------------------------------------------

# function to get tiff image from blob storage

def list_imagefiles_in_blob():
    
    """
    Lists all image files in a specified Azure Blob Storage container.

    This function lists all image files in the specified Azure Blob Storage container.

    Args:
        container_name (str): The name of the Azure Blob Storage container.
        blob_service_client (azure.storage.blob.BlobServiceClient): The Azure Blob Service client.

    Returns:
        list: A list of image files in the specified container.
    """

    connection_string = os.environ["BLOB_CONNECTION_STRING"]
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_name = cfg.blob_container_name
    
    
    files = []
    container_client = blob_service_client.get_container_client(container_name)
    blob_list = container_client.list_blobs()
    for blob in blob_list:
        if blob.name.endswith(".tiff") or blob.name.endswith(".tif"):
            files.append(blob.name)
    return files
    
    
# fundtion to download each file in blob container

def download_imagefile_from_blob(files):
    
    """
    Downloads an image file from Azure Blob Storage.

    This function downloads an image file from Azure Blob Storage to the local file system.

    Args:
        container_name (str): The name of the Azure Blob Storage container.
        blob_service_client (azure.storage.blob.BlobServiceClient): The Azure Blob Service client.
        file (str): The name of the file to be downloaded.

    Returns:
        str: The local file path where the image file was saved.
    """

    connection_string = os.environ["BLOB_CONNECTION_STRING"]
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_name = cfg.blob_container_name
    for file in tqdm(files):
        local_path = file#os.path.join("../", file)
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=file)
        
        with open(local_path, "wb") as f:
            download_stream = blob_client.download_blob()
            f.write(download_stream.readall())
            
# function to upload data folder to blob storage

def upload_to_blob():
    
    """
    Uploads files from a local folder to an Azure Blob Storage container.

    This function uploads files from a local folder to an Azure Blob Storage container.

    Args:
        container_name (str): The name of the Azure Blob Storage container.
        local_folder_path (str): The path to the local folder containing the files to be uploaded.
        blob_service_client (azure.storage.blob.BlobServiceClient): The Azure Blob Service client.

    Returns:
        None
    """

    connection_string = os.environ["BLOB_CONNECTION_STRING"]
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_name = cfg.blob_container_name

    for root, _, files in os.walk(cfg.data_folder):
        logging.info(f"Uploading files from {root}")
        for file in files:
            file_path = os.path.join(root, file)
            blob_path = os.path.join(cfg.data_folder, os.path.relpath(file_path, cfg.data_folder))
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_path)
            
            with open(file_path, "rb") as data:
                blob_client.upload_blob(data, overwrite=True)
    logging.info("Upload complete.")


# OCR functions ---------------------------------------------------------------

def _in_span(word, spans):
    for span in spans:
        if word.span.offset >= span.offset and (word.span.offset + word.span.length) <= (span.offset + span.length):
            return True
    return False


def get_words(page,line):
    result = []
    for word in page.words:
        if _in_span(word, line.spans):
            result.append(word)
    return result


def analyze_read(path):    
    """
    Analyzes a document using Azure Form Recognizer's prebuilt-read model.
    This function reads a document from the specified file path and uses the Azure Form Recognizer
    service to analyze the document. The analysis results are returned.
    Args:
        path (str): The file path to the document to be analyzed.
    Returns:
        DocumentAnalysisResult: The result of the document analysis.
    Raises:
        KeyError: If the environment variables 'FORM_RECOGNIZER_ENDPOINT' or 'FORM_RECOGNIZER_KEY' are not set.
        FileNotFoundError: If the specified file does not exist.
        HttpResponseError: If the request to the Azure Form Recognizer service fails.
    """

    endpoint = os.environ["FORM_RECOGNIZER_ENDPOINT"]
    key = os.environ["FORM_RECOGNIZER_KEY"]
    
    document_analysis_client = DocumentAnalysisClient(
        endpoint=endpoint, credential=AzureKeyCredential(key)
    )

    with open(path, "rb") as f:
        poller = document_analysis_client.begin_analyze_document(
            "prebuilt-read", document=f
        )
    
    result = poller.result()

    return result


def image_to_df(file):
    """
    Converts an image file to a pandas DataFrame by analyzing the text content.
    Args:
        file (str): The path to the image file to be analyzed.
    Returns:
        pd.DataFrame: A DataFrame containing the extracted text data with the following columns:
            - file (str): The path to the image file.
            - line (int): The index of the line in the image.
            - line_content (str): The content of the line.
            - polygon (list): The polygon coordinates of the line.
            - string (str): The content of the word.
            - confidence (float): The confidence score of the word recognition.
    """
    result = analyze_read(file)
    data = []
    pages = result.pages
    
    for page in pages:

        for line_idx, line in enumerate(page.lines):
            words = get_words(page, line)

            # Analyze words.
            for word in words:
                
                data.append(
                    {   "file": file,
                        "line": line_idx,
                        "line_content": line.content,
                        "polygon": line.polygon,
                        "text": word.content,
                        "confidence": word.confidence,
                    }
                )

    df = pd.DataFrame(data)
    return df


def analyze_images(file):
    
    # Convert image ocr results to dataframe
    df = image_to_df(file)
    
    # Filter dataframe using regex
    df_filtered = regex_filter(df)
    
    return df_filtered


# Regex filter functions ------------------------------------------------------

def regex_filter(df):
    """
    Filters a DataFrame based on specific regex patterns in the 'line_content' column.

    This function performs two filtering operations:
    1. Keeps rows where 'line_content' contains at least three consecutive digits.
    2. Removes rows where 'line_content' contains two or more alphabetic characters.

    Parameters:
    df (pandas.DataFrame): The input DataFrame with a 'line_content' column.

    Returns:
    pandas.DataFrame: The filtered DataFrame.
    """

    df = df[df["line_content"].str.contains(r"\d{3,}")]

    df = df[~df["line_content"].str.contains(r"[a-zA-Z].*[a-zA-Z]")]
    

    return df
 

# geospatial functions ---------------------------------------------------------------

def parse_polygon(polygon_str):
    # Use regex to find all coordinates
    coords = re.findall(r'Point\(x=(\d+\.\d+), y=(\d+\.\d+)\)', polygon_str)
    # Convert to list of tuples
    return [(float(x), float(y)) for x, y in coords]


def extract_coordinates(df):
    
    df["polygon"] = df["polygon"].apply(lambda x: [item for sublist in x for item in sublist])
    df["x_min"] = df["polygon"].apply(lambda x: min(x[::2]))
    df["y_min"] = df["polygon"].apply(lambda x: min(x[1::2]))
    df["x_max"] = df["polygon"].apply(lambda x: max(x[::2]))
    df["y_max"] = df["polygon"].apply(lambda x: max(x[1::2]))
    
    #df["polygon"] = df["polygon"].apply(parse_polygon)

    # Create bounding box coordinates
    '''f["x_min"] = df["polygon"].apply(lambda x: min(coord[0] for coord in x))
    df["y_min"] = df["polygon"].apply(lambda x: min(coord[1] for coord in x))
    df["x_max"] = df["polygon"].apply(lambda x: max(coord[0] for coord in x))
    df["y_max"] = df["polygon"].apply(lambda x: max(coord[1] for coord in x))'''

    return df


def Add_edge_columns(df, threshold):

    df["is_edge_x_max"] = df["center_x"] > (df["center_x"].max() - threshold)
    df["is_edge_x_min"] = df["center_x"] < (df["center_x"].min() + threshold)
    df["is_edge_y_max"] = df["center_y"] > (df["center_y"].max() - threshold)
    df["is_edge_y_min"] = df["center_y"] < (df["center_y"].min() + threshold)

    df["is_edge"] = df["is_edge_x_max"] | df["is_edge_x_min"] | df["is_edge_y_max"] | df["is_edge_y_min"]
    
    #remove edge columns
    df = df.drop(columns=["is_edge_x_max", "is_edge_x_min", "is_edge_y_max", "is_edge_y_min"])
    
    return df


def calculate_centroids(df):

    df["center_x"] = (df["x_min"] + df["x_max"]) / 2
    df["center_y"] = (df["y_min"] + df["y_max"]) / 2

    return df


def transform_coordinates(df, tiff):
    """
    Transforms the coordinates in a DataFrame based on the transformation matrix of a TIFF file.

    Args:
        df (pandas.DataFrame): DataFrame containing 'center_x' and 'center_y' columns with coordinates to be transformed.
        tiff (rasterio.io.DatasetReader): TIFF file object containing the transformation matrix.

    Returns:
        pandas.DataFrame: DataFrame with new 'x_coord' and 'y_coord' columns containing the transformed coordinates.
    """
    
    tiff = rio.open(tiff)
    
    transform = tiff.transform
    df["x_coord"] = df["center_x"] * transform.a + transform.c
    df["y_coord"] = df["center_y"] * transform.e + transform.f
    return df


def create_shapefile(df, transformation, filename):
        
    data = df[["file","transformation", "line","line_content", "text","confidence", "x_coord", "y_coord",
                "x_min", "y_min", "x_max", "y_max", "is_edge"]]

    geometry = [Point(xy) for xy in zip(data["x_coord"], data["y_coord"])]
    gdf = gpd.GeoDataFrame(data, geometry=geometry)

    if not os.path.exists(os.path.join(cfg.shp_folder, "images")):
        os.mkdir(os.path.join(cfg.shp_folder, "images"))
    
    #output_path = os.path.join(cfg.shp_folder, "images", f"{filename}.shp")
    #gdf.to_file(output_path)
    
    return gdf
    

def extract_geospatial_data(df, transformation, tiff):
    
    filename = os.path.splitext(os.path.basename(tiff))[0]
    df = extract_coordinates(df)
    df = calculate_centroids(df)
    df = Add_edge_columns(df, threshold=110)
    df = transform_coordinates(df, tiff)
    gdf = create_shapefile(df=df, transformation=transformation, filename=filename)
    return gdf


# Image processing functions --------------------------------------------------

def remove_red_colours(file, red_threshold=100, non_red_threshold=200):

    img = Image.open(file)

    # Ensure the image is in RGB mode
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # Convert image to numpy array
    img_array = np.array(img)

    # Create a mask for red pixels (where red channel is dominant)
    red_mask = (img_array[:, :, 0] > red_threshold) & (img_array[:, :, 1] < non_red_threshold) & (img_array[:, :, 2] < non_red_threshold)

    # Turn all red colors to white
    img_array[red_mask] = [255, 255, 255]

    # Convert numpy array back to image
    img = Image.fromarray(img_array)

    # save image to file in ../images/red_removed, 
    # create ../images/red_removed folder if not exists
    
    if not os.path.exists(cfg.red_removed_folder):
        os.mkdir(cfg.red_removed_folder)
    
    img.save(os.path.join(cfg.red_removed_folder, os.path.basename(file)))


def remove_noise(file, noise_threshold=200):

    img = Image.open(file)

    # Ensure the image is in RGB mode
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # Convert image to numpy array
    img_array = np.array(img)

    # Create a mask for noisy pixels (where all channels are below the threshold)
    noise_mask = (img_array[:, :, 0] < noise_threshold) & (img_array[:, :, 1] < noise_threshold) & (img_array[:, :, 2] < noise_threshold)

    # Turn all noisy colors to white
    img_array[noise_mask] = [255, 255, 255]

    # Convert numpy array back to image
    img = Image.fromarray(img_array)

    if not os.path.exists(cfg.noise_removed_folder):
        os.mkdir(cfg.noise_removed_folder)
        
    img.save(os.path.join(cfg.noise_removed_folder, os.path.basename(file)))


def otsu_thresholding(file):

    img = Image.open(file)

    # Ensure the image is in RGB mode
    if img.mode != 'RGB':
        img = img.convert('RGB')


    # Convert RGB image to grayscale using PIL
    img_gray = img.convert('L')

    # Convert grayscale image to numpy array
    img_gray_array = np.array(img_gray)

    # Apply Otsu thresholding
    threshold = 127
    img_otsu = img_gray_array > threshold
    img_otsu = img_otsu.astype(np.uint8) * 255

    # Convert the numpy array back to a PIL Image
    img_otsu_pil = Image.fromarray(img_otsu)

    if not os.path.exists(cfg.otsu_threshold_folder):
        os.mkdir(cfg.otsu_threshold_folder)
        
    img_otsu_pil.save(os.path.join(cfg.otsu_threshold_folder, os.path.basename(file)))


def inverse_otsu_thresholding(file):

    # Read the image using OpenCV
    image = cv2.imread(file)
    
    # Check if the image was loaded correctly
    if image is None:
        raise ValueError("Error: Image not loaded correctly.")
    
    # Convert the image to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Threshold the image using Otsu's thresholding method
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

    # Convert the thresholded image to a PIL Image
    inv_otsu_img = Image.fromarray(thresh)
    
    if not os.path.exists(cfg.inverse_otsu_threshold_folder):
        os.mkdir(cfg.inverse_otsu_threshold_folder)
        
    inv_otsu_img.save(os.path.join(cfg.inverse_otsu_threshold_folder, os.path.basename(file)))


def remove_background(file, threshold=150, blur_size=15):

    image = cv2.imread(file)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    blurred = cv2.GaussianBlur(gray, (blur_size, blur_size), 0)
    _, mask = cv2.threshold(blurred, threshold, 255, cv2.THRESH_BINARY_INV)
    result = cv2.bitwise_and(image, image, mask=mask)
    result[mask == 0] = [255, 255, 255]  # Set background to white

    # convert the result to a PIL Image
    img = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(cv2.cvtColor(result, cv2.COLOR_BGR2RGB))

    if not os.path.exists(cfg.background_removed_folder):
        os.mkdir(cfg.background_removed_folder)
    
    img_pil.save(os.path.join(cfg.background_removed_folder, os.path.basename(file)))


def grayscale(file):
    img = Image.open(file)
    img_gray = img.convert('L')
    
    if not os.path.exists(cfg.grayscale_folder):
        os.mkdir(cfg.grayscale_folder)
        
    img_gray.save(os.path.join(cfg.grayscale_folder, os.path.basename(file)))
    

'''
from PIL import Image, ImageOps, ImageFilter
import cv2
import numpy as np
import matplotlib.pyplot as plt

# Load the image
file_path = '/mnt/data/DRN_9.tif'
image = Image.open(file_path)

# Step 1: Convert to grayscale
gray_image = ImageOps.grayscale(image)

# Step 2: Apply Gaussian blur to reduce noise
blurred_image = gray_image.filter(ImageFilter.GaussianBlur(radius=1))

# Convert to OpenCV format for further processing
cv_image = np.array(blurred_image)

# Step 3: Apply adaptive thresholding for binarization
# Using adaptive Gaussian thresholding for better handling of varying lighting
thresholded_image = cv2.adaptiveThreshold(cv_image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                          cv2.THRESH_BINARY, 11, 2)

# Step 4: Morphological Transformations - Erosion followed by Dilation (opening) to clean up small noise
kernel = np.ones((2, 2), np.uint8)
processed_image = cv2.morphologyEx(thresholded_image, cv2.MORPH_OPEN, kernel)

# Step 5: Display the result
plt.figure(figsize=(10, 5))
plt.imshow(processed_image, cmap='gray')
plt.axis('off')
plt.title("Transformed Image for Optimal OCR")
plt.show()

# Save the processed image for further OCR
processed_image_path = '/mnt/data/processed_DRN_9_for_OCR.png'
Image.fromarray(processed_image).save(processed_image_path)

processed_image_path
'''