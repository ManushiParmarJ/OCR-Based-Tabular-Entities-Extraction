import logging
from pathlib import Path

from azure.core.exceptions import AzureError
from pypdf.errors import PdfReadError

from app.config import (
    CONTAINER_NAME,
    ENDPOINT,
    KEY,
    PDF_PAGES_PER_CHUNK,
    STORAGE_CONNECTION_STRING,
)
from app.services.blob_storage import BlobStorageService
from app.services.DI import DocumentService
from app.services.pipeline import process_pdf_blob


logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
OUTPUT_DIR = Path("output")


def process_container_pdfs() -> int:
    blob_storage = BlobStorageService(STORAGE_CONNECTION_STRING, CONTAINER_NAME)
    document_service = DocumentService(ENDPOINT, KEY)
    failed_blobs: list[str] = []
    processed_count = 0

    for blob_name in blob_storage.list_pdf_blobs():
        logging.info("Processing blob %s", blob_name)
        try:
            output_path = process_pdf_blob(
                blob_name,
                blob_storage,
                document_service,
                OUTPUT_DIR,
                PDF_PAGES_PER_CHUNK,
            )
        except (AzureError, PdfReadError, RuntimeError, ValueError, OSError) as exc:
            logging.error("Failed to process blob %s: %s", blob_name, exc)
            failed_blobs.append(blob_name)
            continue

        logging.info("Saved extracted Markdown to %s", output_path)
        processed_count += 1

    logging.info("Processed %d PDF blob(s)", processed_count)
    if failed_blobs:
        logging.error("%d PDF blob(s) failed", len(failed_blobs))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(process_container_pdfs())
