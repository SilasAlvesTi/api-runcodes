"""Prepare a bounded, text-only preview of a submitted source file or ZIP."""

import mimetypes
import zlib
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

from rest_framework.exceptions import APIException, ParseError


MAX_ORIGINAL_BYTES = 1_000_000
MAX_PREVIEW_BYTES = 2_000_000
MAX_ZIP_MEMBERS = 50
TEXT_APPLICATION_TYPES = {
    "application/json",
    "application/javascript",
    "application/xml",
    "application/x-httpd-php",
}


class PreviewTooLarge(APIException):
    status_code = 413
    default_detail = "Submission is too large to preview."


class PreviewUnavailable(APIException):
    status_code = 415
    default_detail = "Submission cannot be displayed as source text."


def read_original(stored):
    body = stored["Body"]
    if stored.get("ContentLength") is not None and stored["ContentLength"] > MAX_ORIGINAL_BYTES:
        body.close()
        raise PreviewTooLarge()
    try:
        content = body.read(MAX_ORIGINAL_BYTES + 1)
    finally:
        body.close()
    if len(content) > MAX_ORIGINAL_BYTES:
        raise PreviewTooLarge()
    return content


def decode_source(path, content):
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type and not (
        mime_type.startswith("text/") or mime_type in TEXT_APPLICATION_TYPES
    ):
        return None
    if b"\x00" in content:
        return None
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    if any(ord(character) < 32 and character not in "\r\n\t\f" for character in text):
        return None
    return text


def preview_files(filename, original):
    if Path(filename).suffix.lower() != ".zip":
        content = decode_source(filename, original)
        if content is None:
            raise PreviewUnavailable()
        return [{"path": filename, "content": content}], []

    files = []
    omitted_files = []
    total_bytes = 0
    try:
        with ZipFile(BytesIO(original)) as archive:
            members = archive.infolist()
            if len(members) > MAX_ZIP_MEMBERS:
                raise PreviewTooLarge("ZIP has too many entries to preview.")
            for member in members:
                if member.is_dir():
                    continue
                path = member.filename.replace("\\", "/")
                normalized = PurePosixPath(path)
                if path.startswith("/") or ".." in normalized.parts or len(path) > 255:
                    omitted_files.append(path)
                    continue
                mime_type, _ = mimetypes.guess_type(path)
                if mime_type and not (
                    mime_type.startswith("text/") or mime_type in TEXT_APPLICATION_TYPES
                ):
                    omitted_files.append(path)
                    continue
                if total_bytes + member.file_size > MAX_PREVIEW_BYTES:
                    raise PreviewTooLarge("ZIP contents are too large to preview.")
                with archive.open(member) as source:
                    content = source.read(MAX_PREVIEW_BYTES - total_bytes + 1)
                total_bytes += len(content)
                if total_bytes > MAX_PREVIEW_BYTES:
                    raise PreviewTooLarge("ZIP contents are too large to preview.")
                decoded = decode_source(path, content)
                if decoded is None:
                    omitted_files.append(path)
                else:
                    files.append({"path": str(normalized), "content": decoded})
    except (BadZipFile, RuntimeError, NotImplementedError, zlib.error) as exc:
        raise ParseError("Invalid or unsupported ZIP file.") from exc
    return files, omitted_files
