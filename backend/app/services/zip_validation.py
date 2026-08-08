"""ZIP upload validation helpers (no code execution)."""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from app.core.exceptions import ValidationAppError

MAX_ZIP_BYTES = 50 * 1024 * 1024  # 50 MiB
MAX_UNCOMPRESSED_BYTES = 200 * 1024 * 1024  # 200 MiB
MAX_ENTRY_COUNT = 5_000


@dataclass(frozen=True)
class ZipValidationResult:
    entry_count: int
    uncompressed_size: int
    filenames: list[str]


def validate_zip_upload(filename: str, payload: bytes) -> ZipValidationResult:
    """Validate a ZIP archive without extracting it to disk."""
    from app.core.config import get_settings

    settings = get_settings()
    max_zip_bytes = max(1, settings.max_zip_upload_mb) * 1024 * 1024

    if not filename.lower().endswith(".zip"):
        raise ValidationAppError("Only .zip archives are accepted.")
    if len(payload) == 0:
        raise ValidationAppError("Uploaded archive is empty.")
    if len(payload) > max_zip_bytes:
        raise ValidationAppError(
            f"Archive exceeds the {settings.max_zip_upload_mb} MB upload limit."
        )

    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            infos = archive.infolist()
    except zipfile.BadZipFile as exc:
        raise ValidationAppError("Invalid ZIP archive.") from exc

    if len(infos) > MAX_ENTRY_COUNT:
        raise ValidationAppError("Archive contains too many files.")

    total_uncompressed = 0
    filenames: list[str] = []
    for info in infos:
        name = info.filename.replace("\\", "/")
        if name.startswith("/") or name.startswith("\\"):
            raise ValidationAppError("Archive contains absolute paths.")
        parts = [part for part in name.split("/") if part]
        if any(part == ".." for part in parts):
            raise ValidationAppError("Archive contains path traversal entries.")
        total_uncompressed += max(info.file_size, 0)
        if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
            raise ValidationAppError("Archive uncompressed size exceeds the limit.")
        if not info.is_dir():
            filenames.append(name)

    compression_ratio = total_uncompressed / max(len(payload), 1)
    if compression_ratio > 100 and total_uncompressed > 10 * 1024 * 1024:
        raise ValidationAppError("Archive compression ratio looks unsafe.")

    return ZipValidationResult(
        entry_count=len(filenames),
        uncompressed_size=total_uncompressed,
        filenames=filenames[:50],
    )
