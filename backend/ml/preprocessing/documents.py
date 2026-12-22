"""Bounded local PDF and DOCX document extraction. No external services."""

import re
import zipfile
from pathlib import Path, PurePosixPath

from docx import Document
from docx.table import Table
from pypdf import PdfReader

MAX_PAGES = 30
MAX_TEXT = 100_000
MAX_EXPANDED = 25 * 1024 * 1024
PDF_TYPE = "application/pdf"
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class DocumentError(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def validate_zip(path: Path):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > 100 or sum(entry.file_size for entry in entries) > MAX_EXPANDED:
            raise DocumentError("archive_limit", "DOCX exceeds the safe expanded document limits.")
        names = {entry.filename for entry in entries}
        if len(names) != len(entries) or not {"[Content_Types].xml", "word/document.xml"} <= names:
            raise DocumentError("invalid_docx", "This is not a valid DOCX document.")
        total = 0
        for entry in entries:
            name = entry.filename
            if (
                PurePosixPath(name).is_absolute()
                or ".." in PurePosixPath(name).parts
                or "\\" in name
                or ":" in name
                or entry.flag_bits & 1
                or (entry.external_attr >> 16) & 0o170000 == 0o120000
                or any(token in name.lower() for token in ("vbaproject", "embeddings/", "activex/"))
            ):
                raise DocumentError("unsafe_docx", "Encrypted or unsafe DOCX content is unsupported.")
            if entry.is_dir():
                continue
            with archive.open(entry) as member:
                data = member.read(MAX_EXPANDED - total + 1)
                total += len(data)
            if total > MAX_EXPANDED:
                raise DocumentError("archive_limit", "DOCX exceeds the safe expanded document limits.")
            if name.endswith((".xml", ".rels")) and re.search(
                rb"<!\s*(?:DOCTYPE|ENTITY)", data.replace(b"\0", b""), re.I
            ):
                raise DocumentError("unsafe_docx", "Document entity declarations are unsupported.")


def extract_pdf(path):
    reader = PdfReader(path, strict=True)
    if reader.is_encrypted:
        raise DocumentError("encrypted", "Password-protected PDFs are unsupported.")
    if len(reader.pages) > MAX_PAGES:
        raise DocumentError("page_limit", "PDF exceeds the 30-page processing limit.")
    pages, warnings = [], []
    image_only = False
    length = 0
    for number, page in enumerate(reader.pages, 1):
        contents = page.get_contents()
        if contents and len(contents.get_data()) > MAX_EXPANDED:
            raise DocumentError("page_limit", "PDF page content exceeds the safe processing limit.")
        value = page.extract_text() or ""
        length += len(value)
        if length > MAX_TEXT:
            raise DocumentError("text_limit", "Document exceeds the extracted text limit.")
        if not value.strip():
            resources = page.get("/Resources")
            objects = resources.get_object().get("/XObject") if resources else None
            if objects:
                image_only |= any(obj.get_object().get("/Subtype") == "/Image" for obj in objects.get_object().values())
            warnings.append(f"Page {number} has no selectable text; it may require OCR.")
        pages.append(value)
    text = "\n\n".join(pages)
    if not text.strip():
        if image_only:
            raise DocumentError("ocr_required", "This image-only PDF needs OCR. Use a text-based PDF or manual entry.")
        raise DocumentError(
            "empty", "PDF has no readable text. If text is outlined or scanned, use a text-based PDF or manual entry."
        )
    return text, warnings


def extract_docx(path):
    validate_zip(path)
    document = Document(path)
    blocks = []
    length = 0
    warnings = []
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            value = "\n".join(" | ".join(cell.text for cell in row.cells) for row in block.rows)
            if "Table text was extracted in row order; verify column relationships." not in warnings:
                warnings.append("Table text was extracted in row order; verify column relationships.")
        else:
            value = block.text
        length += len(value)
        if length > MAX_TEXT:
            raise DocumentError("text_limit", "Document exceeds the extracted text limit.")
        blocks.append(value)
    text = "\n".join(blocks)
    if not text.strip():
        raise DocumentError("empty", "Document contains no readable text.")
    if document.inline_shapes:
        warnings.append("Images are omitted from extraction; review any image-based information.")
    return text, warnings


def extract_document(path: Path, media_type: str):
    try:
        with path.open("rb") as stream:
            signature = stream.read(8)
        if media_type == PDF_TYPE and signature.startswith(b"%PDF-"):
            text, warnings = extract_pdf(path)
        elif media_type == DOCX_TYPE and signature.startswith(b"PK\x03\x04"):
            text, warnings = extract_docx(path)
        else:
            raise DocumentError("invalid_format", "File content does not match the selected document type.")
        if "\x00" in text:
            text = text.replace("\x00", "")
            warnings.append("Non-text null characters were removed from extracted content.")
        return text.encode("utf-8", errors="replace").decode("utf-8"), warnings
    except DocumentError:
        raise
    except MemoryError:
        raise DocumentError("resource_limit", "Document exceeded parser memory limits.") from None
    except Exception:
        raise DocumentError("malformed", "Document is malformed or unreadable.") from None
