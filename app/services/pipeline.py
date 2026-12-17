from contextlib import suppress
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from app.services.blob_storage import BlobStorageService
from app.services.DI import DocumentService


def process_pdf_blob(
    blob_name: str,
    blob_storage: BlobStorageService,
    document_service: DocumentService,
    output_dir: Path,
    pages_per_chunk: int,
) -> Path:
    if not blob_name.lower().endswith(".pdf"):
        raise ValueError(f"Blob is not a PDF: {blob_name}")

    file_bytes = blob_storage.download_blob(blob_name)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{PurePosixPath(blob_name).stem}.md"
    temporary_path: Path | None = None

    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=output_dir,
            prefix=f".{output_path.stem}-",
            suffix=".tmp",
            delete=False,
        ) as output_file:
            temporary_path = Path(output_file.name)
            for index, markdown in enumerate(
                document_service.iter_markdown_chunks(file_bytes, pages_per_chunk)
            ):
                if index:
                    output_file.write("\n\n")
                output_file.write(markdown)

        temporary_path.replace(output_path)
        return output_path
    finally:
        if temporary_path is not None:
            with suppress(FileNotFoundError):
                temporary_path.unlink()
