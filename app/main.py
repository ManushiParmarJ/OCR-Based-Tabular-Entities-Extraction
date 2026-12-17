from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import uuid4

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


app = FastAPI()

service = DocumentService(ENDPOINT, KEY)
blob_storage = BlobStorageService(STORAGE_CONNECTION_STRING, CONTAINER_NAME)

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


@app.post("/extract")
def extract_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    filename = Path(file.filename).name
    blob_name = f"{uuid4().hex}/{filename}"
    file.file.seek(0)
    blob_storage.upload_pdf(blob_name, file.file)
    output_path = process_pdf_blob(
        blob_name,
        blob_storage,
        service,
        OUTPUT_DIR,
        PDF_PAGES_PER_CHUNK,
    )

    return FileResponse(
        path=output_path,
        filename=f"{Path(filename).stem}.md",
        media_type="text/markdown"
    )