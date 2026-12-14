"""PDF text extraction (in memory only: nothing is written to disk)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO, Union

try:  # PyMuPDF >= 1.24.3 exposes `pymupdf`; older versions expose `fitz`
    import pymupdf as _pdf
except ImportError:  # pragma: no cover
    import fitz as _pdf  # type: ignore

MAX_PAGES = 10


class ResumeParseError(ValueError):
    """Raised when a file cannot be read as a text-based PDF resume."""


@dataclass
class Extraction:
    text: str
    pages: int


def extract_pdf(source: Union[bytes, bytearray, BinaryIO]) -> Extraction:
    """Extract text from PDF bytes or a binary file-like object."""
    data = bytes(source) if isinstance(source, (bytes, bytearray)) else source.read()
    if not data[:5] == b"%PDF-":
        raise ResumeParseError("This file is not a PDF.")
    try:
        doc = _pdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # corrupted file
        raise ResumeParseError(f"Could not open the PDF: {exc}") from exc
    with doc:
        if doc.needs_pass:
            raise ResumeParseError("The PDF is password protected.")
        pages = doc.page_count
        if pages > MAX_PAGES:
            raise ResumeParseError(f"The PDF has {pages} pages; resumes should be at most {MAX_PAGES}.")
        text = "\n".join(page.get_text() for page in doc).strip()
    if len(text) < 50:
        raise ResumeParseError(
            "No readable text found. The PDF may be a scanned image; "
            "export it from Word or Google Docs as a text-based PDF."
        )
    return Extraction(text=text, pages=pages)
