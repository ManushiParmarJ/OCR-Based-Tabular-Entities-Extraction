from collections.abc import Iterator
from typing import BinaryIO

from azure.storage.blob import BlobServiceClient, ContentSettings


class BlobStorageService:
    def __init__(
        self, connection_string: str | None, container_name: str | None
    ) -> None:
        if not connection_string or not container_name:
            raise ValueError(
                "AZURE_BLOB_STORAGE_CONNECTION_STRING and "
                "AZURE_BLOB_STORAGE_CONTAINER_NAME must be configured"
            )

        self.container_client = BlobServiceClient.from_connection_string(
            connection_string
        ).get_container_client(container_name)

    def upload_pdf(self, blob_name: str, file_data: bytes | BinaryIO) -> None:
        self.container_client.upload_blob(
            name=blob_name,
            data=file_data,
            overwrite=True,
            content_settings=ContentSettings(content_type="application/pdf"),
        )

    def download_blob(self, blob_name: str) -> bytes:
        return self.container_client.download_blob(blob_name).readall()

    def list_pdf_blobs(self) -> Iterator[str]:
        for blob in self.container_client.list_blobs():
            if blob.name.lower().endswith(".pdf"):
                yield blob.name
