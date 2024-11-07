
import os

from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.storage.blob import BlobServiceClient

import pandas as pd

import geopandas as gpd
from shapely.geometry import Point

import cv2
from PIL import Image
import numpy as np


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
    container_name = "draenkort"
    
    
    files = []
    container_client = blob_service_client.get_container_client(container_name)
    blob_list = container_client.list_blobs()
    for blob in blob_list:
        if blob.name.endswith(".tiff") or blob.name.endswith(".tif"):
            files.append(blob.name)
    return files
    
    
# fundtion to download each file in blob container

def download_imagefile_from_blob(file):
    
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
    container_name = "draenkort"
    
    local_path = os.path.join("../", file)
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=file)
    
    with open(local_path, "wb") as f:
        download_stream = blob_client.download_blob()
        f.write(download_stream.readall())


    
    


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

def extract_coordinates(df):

    df["polygon"] = df["polygon"].apply(lambda x: [item for sublist in x for item in sublist])
    df["x_min"] = df["polygon"].apply(lambda x: min(x[::2]))
    df["y_min"] = df["polygon"].apply(lambda x: min(x[1::2]))
    df["x_max"] = df["polygon"].apply(lambda x: max(x[::2]))
    df["y_max"] = df["polygon"].apply(lambda x: max(x[1::2]))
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
    transform = tiff.transform
    df["x_coord"] = df["center_x"] * transform.a + transform.c
    df["y_coord"] = df["center_y"] * transform.e + transform.f
    return df


def create_shapefile(df, filename):

    data = df[["file","line","line_content", "text","confidence", "x_coord", "y_coord",
                "x_min", "y_min", "x_max", "y_max"]]

    geometry = [Point(xy) for xy in zip(data["x_coord"], data["y_coord"])]
    gdf = gpd.GeoDataFrame(data, geometry=geometry)

    output_path = os.path.join("../","shapefiles", f"{filename}.shp")
    gdf.to_file(output_path)
    


def extract_geospatial_data(df, tiff, filename):
    
        df = extract_coordinates(df)
        df = calculate_centroids(df)
        df = transform_coordinates(df, tiff)
        create_shapefile(df, filename)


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

    return img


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

    return img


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

    return img_otsu_pil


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
    
    
    return inv_otsu_img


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

    return img_pil
