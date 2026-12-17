from collections.abc import Iterator

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat
from azure.core.exceptions import AzureError
from azure.core.credentials import AzureKeyCredential

from app.services.pdf_preprocessor import iter_pdf_chunks


class DocumentService:

    def __init__(self, endpoint: str | None, key: str | None):
        if not endpoint or not key:
            raise ValueError("AZURE_DI_ENDPOINT and AZURE_DI_KEY must be configured")

        self.client = DocumentIntelligenceClient(
            endpoint=endpoint,
            credential=AzureKeyCredential(key)
        )

    def extract_markdown(self, file_bytes: bytes) -> str:

        poller = self.client.begin_analyze_document(
            model_id="prebuilt-layout",
            body=file_bytes,
            content_type="application/pdf",
            output_content_format=DocumentContentFormat.MARKDOWN
        )

        result = poller.result()

        if result.content is None:
            raise RuntimeError("Document Intelligence returned no extracted content")

        return result.content

    def iter_markdown_chunks(
        self, file_bytes: bytes, pages_per_chunk: int
    ) -> Iterator[str]:
        for start_page, end_page, chunk_bytes in iter_pdf_chunks(
            file_bytes, pages_per_chunk
        ):
            try:
                yield self.extract_markdown(chunk_bytes)
            except AzureError as exc:
                raise RuntimeError(
                    f"Document Intelligence failed for PDF pages "
                    f"{start_page}-{end_page}"
                ) from exc

    def extract_markdown_chunks(
        self, file_bytes: bytes, pages_per_chunk: int
    ) -> str:
        return "\n\n".join(
            self.iter_markdown_chunks(file_bytes, pages_per_chunk)
        )