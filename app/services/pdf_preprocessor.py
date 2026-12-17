from collections.abc import Iterator
from io import BytesIO

from pypdf import PdfReader, PdfWriter


def iter_pdf_chunks(
    file_bytes: bytes, pages_per_chunk: int
) -> Iterator[tuple[int, int, bytes]]:
    if pages_per_chunk < 1:
        raise ValueError("pages_per_chunk must be at least 1")

    reader = PdfReader(BytesIO(file_bytes))
    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported")

    page_count = len(reader.pages)
    if page_count == 0:
        raise ValueError("The PDF contains no pages")

    for start_index in range(0, page_count, pages_per_chunk):
        end_index = min(start_index + pages_per_chunk, page_count)
        writer = PdfWriter()
        for page_index in range(start_index, end_index):
            writer.add_page(reader.pages[page_index])

        chunk_stream = BytesIO()
        writer.write(chunk_stream)
        yield start_index + 1, end_index, chunk_stream.getvalue()
