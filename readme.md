# ExtractDoc

ExtractDoc converts PDF documents to Markdown using Azure AI Document
Intelligence. It reads PDFs already stored in Azure Blob Storage, or accepts a
PDF through a FastAPI endpoint. Extracted Markdown is saved locally in the
`output` directory.

## Architecture

```mermaid
flowchart TD
    Batch["Batch command: python -m app.process_blobs"]
    API["FastAPI: POST /extract"]
    Blob["Azure Blob Storage container"]
    Pipeline["Shared PDF processing pipeline"]
    Split["PDF preprocessing: pypdf page chunks"]
    DI["Azure AI Document Intelligence: prebuilt-layout"]
    Merge["Join Markdown chunks in page order"]
    Output["Local output: output/*.md"]
    Response["Markdown file response"]

    Batch -->|"List PDFs, one at a time"| Blob
    API -->|"Upload PDF under a unique blob prefix"| Blob
    Blob -->|"Download PDF"| Pipeline
    Pipeline --> Split
    Split -->|"Send each chunk sequentially"| DI
    DI -->|"Markdown per chunk"| Merge
    Merge --> Output
    Output -->|"For API uploads"| Response
```

### Project components

| Component | Responsibility |
| --- | --- |
| `app/process_blobs.py` | Batch entry point: lists PDF blobs and processes them sequentially. |
| `app/main.py` | FastAPI application and upload endpoint. |
| `app/config.py` | Loads environment variables and validates the chunk page limit. |
| `app/services/blob_storage.py` | Lists, uploads and downloads blobs. |
| `app/services/pdf_preprocessor.py` | Checks the PDF and produces page-bounded PDF chunks. |
| `app/services/DI.py` | Sends each chunk to Document Intelligence and retrieves Markdown. |
| `app/services/pipeline.py` | Coordinates downloading, extraction and local output. |

## Processing flow

1. **Choose a source.** The batch command lists `.pdf` blobs in the configured
   container. Alternatively, `POST /extract` uploads a PDF under a unique
   prefix in that container and processes it.
2. **Download and preprocess.** The pipeline downloads the selected blob into
   memory. `pypdf` checks the document and splits its pages into consecutive
   chunks of at most `PDF_PAGES_PER_CHUNK` pages. Empty and encrypted PDFs are
   rejected.
3. **Extract.** Each chunk is sent sequentially to the Azure Document
   Intelligence `prebuilt-layout` model, requesting Markdown output.
4. **Combine and save.** The returned Markdown is written in chunk order,
   separated by blank lines, to a temporary file. After all chunks succeed,
   that file replaces `output/<PDF filename without extension>.md`. If
   processing fails, an existing output file is preserved.
5. **Return or continue.** The API returns the Markdown file in its response.
   The batch runner logs the result and moves to the next PDF.

## Setup

### Prerequisites

- Python 3.10 or later and the project's virtual environment.
- An Azure Storage account with an existing container containing PDFs. The
  configured connection string must permit the operations used: listing and
  downloading blobs for batch processing, and uploading for the API.
- An Azure AI Document Intelligence resource with an endpoint and key.

From the project directory in PowerShell, install the dependencies in the
existing virtual environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you do not already have a configured `.env`,
then provide the values below. Keep credentials private and do not commit
`.env`.

| Variable | Description |
| --- | --- |
| `AZURE_DI_ENDPOINT` | Document Intelligence resource endpoint. |
| `AZURE_DI_KEY` | Document Intelligence resource key. |
| `AZURE_BLOB_STORAGE_CONNECTION_STRING` | Azure Storage connection string. |
| `AZURE_BLOB_STORAGE_CONTAINER_NAME` | Existing input container name, for example `data`. |
| `PDF_PAGES_PER_CHUNK` | Optional positive integer; defaults to `50`. Add it to `.env` to override the default. |

The application uses the configured container name; ensure it matches the
container in your storage account.

## Run

### Process PDFs already in Blob Storage

Upload PDFs to the configured container, then run:

```powershell
.\venv\Scripts\python.exe -m app.process_blobs
```

The command processes the listed PDFs one at a time and logs successes and
failures. It continues after a per-file processing failure and exits with code
`1` if any file failed. This is a one-off batch command, not a background
watcher: run it again or schedule it externally to process later uploads.
Each run processes all listed PDFs again.

### Upload through the API

Start the application:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app
```

Send a PDF as the multipart form field `file`:

```powershell
curl.exe -X POST -F "file=@C:\path\to\document.pdf" `
  http://127.0.0.1:8000/extract -o document.md
```

The endpoint also saves the result under `output` and leaves the uploaded
PDF in Blob Storage. Interactive API documentation is available at
`http://127.0.0.1:8000/docs`.

## Important behavior and limits

- Only PDF files are supported. Output is local Markdown, not a blob upload.
- Output names use only the PDF's base name, not its blob path. PDFs with the
  same base name overwrite the same Markdown file after successful processing.
- The entire source PDF is downloaded into memory before chunking. Chunking
  limits pages per request, not the byte size of a chunk; unusually large
  pages may still exceed Azure service limits. Set a smaller page limit if
  appropriate for your documents and service tier.
- Splitting can affect layout interpretation across chunk boundaries. Azure
  credentials, network access and Document Intelligence service availability
  are required for extraction.

## Tests

Run the local preprocessing and pipeline tests with:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

These tests use generated PDFs and fake services; they do not verify a live
Azure connection.
