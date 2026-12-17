import os
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv("AZURE_DI_ENDPOINT")
KEY = os.getenv("AZURE_DI_KEY")

STORAGE_CONNECTION_STRING = os.getenv(
   "AZURE_BLOB_STORAGE_CONNECTION_STRING"
)

CONTAINER_NAME = os.getenv("AZURE_BLOB_STORAGE_CONTAINER_NAME")

PDF_PAGES_PER_CHUNK = int(os.getenv("PDF_PAGES_PER_CHUNK", "50"))
if PDF_PAGES_PER_CHUNK < 1:
    raise ValueError("PDF_PAGES_PER_CHUNK must be at least 1")
