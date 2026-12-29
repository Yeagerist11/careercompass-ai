import hashlib
import unicodedata
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadhandler import FileUploadHandler
from rest_framework.exceptions import APIException, UnsupportedMediaType, ValidationError

from ml.preprocessing.documents import DOCX_TYPE, PDF_TYPE


class TooLarge(APIException):
    status_code = 413
    default_code = "file_too_large"
    default_detail = "The resume exceeds the configured upload size limit."


class StorageUnavailable(APIException):
    status_code = 503
    default_code = "resume_storage_unavailable"
    default_detail = "Private resume storage is unavailable. Please try again later."


class ResumeSizeHandler(FileUploadHandler):
    """Bound total file bytes before handing chunks to disk/memory handlers."""

    received = 0

    def receive_data_chunk(self, raw_data, start):
        self.received += len(raw_data)
        if self.received > settings.RESUME_MAX_BYTES:
            raise TooLarge()
        return raw_data

    def file_complete(self, file_size):
        return None


def private_storage():
    return FileSystemStorage(
        location=settings.MEDIA_ROOT, file_permissions_mode=0o600, directory_permissions_mode=0o700
    )


def validate_upload(file):
    if file.size > settings.RESUME_MAX_BYTES:
        raise TooLarge()
    if not file.size:
        raise ValidationError({"file": ["Choose a nonempty PDF or DOCX document."]})
    name = unicodedata.normalize("NFKC", file.name).replace("\\", "/").split("/")[-1]
    name = "".join(char for char in name if char.isprintable() and unicodedata.category(char)[0] != "C")[:255]
    suffix = Path(name).suffix.lower()
    prefix = file.read(8)
    file.seek(0)
    if suffix == ".pdf" and prefix.startswith(b"%PDF-"):
        media_type = PDF_TYPE
    elif suffix == ".docx" and prefix.startswith(b"PK\x03\x04"):
        media_type = DOCX_TYPE
    else:
        raise UnsupportedMediaType("file", detail="Choose a PDF or DOCX whose contents match its extension.")
    return name, suffix, media_type


def store(file, suffix):
    digest = hashlib.sha256()
    for chunk in file.chunks():
        digest.update(chunk)
    file.seek(0)
    try:
        key = private_storage().save(f"{uuid4().hex}{suffix}", file)
    except OSError as exc:
        raise StorageUnavailable() from exc
    return key, digest.hexdigest()
