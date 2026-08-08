"""Safe ZIP extraction into isolated temporary workspaces."""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

from app.core.exceptions import ValidationAppError
from app.review_engine.limits import get_review_limits
from app.services.zip_validation import validate_zip_upload
from app.storage import get_storage_backend


@dataclass
class Workspace:
    root: Path
    source_root: Path

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _safe_join(base: Path, member: str) -> Path:
    cleaned = member.replace("\\", "/").lstrip("/")
    parts = [part for part in cleaned.split("/") if part and part != "."]
    if any(part == ".." for part in parts):
        raise ValidationAppError("Archive contains path traversal entries.")
    target = (base / Path(*parts)).resolve()
    if not str(target).startswith(str(base.resolve())):
        raise ValidationAppError("Archive extraction escaped workspace.")
    return target


def create_workspace_from_storage_key(storage_key: str, filename: str = "source.zip") -> Workspace:
    """Download stored ZIP, validate, and extract into an isolated temp directory."""
    limits = get_review_limits()
    storage = get_storage_backend()
    if not storage.exists(storage_key):
        raise ValidationAppError("Uploaded source archive was not found.")
    payload = storage.download(storage_key)
    validate_zip_upload(filename if filename.endswith(".zip") else f"{filename}.zip", payload)

    root = Path(tempfile.mkdtemp(prefix="cg-review-"))
    source_root = root / "src"
    source_root.mkdir(parents=True, exist_ok=True)
    zip_path = root / "upload.zip"
    zip_path.write_bytes(payload)

    extracted = 0
    files = 0
    try:
        with zipfile.ZipFile(zip_path) as archive:
            for info in archive.infolist():
                name = info.filename.replace("\\", "/")
                if name.endswith("/"):
                    continue
                if info.is_dir():
                    continue
                # Reject symlinks
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValidationAppError("Archive contains symbolic links.")
                target = _safe_join(source_root, name)
                extracted += max(info.file_size, 0)
                files += 1
                if files > limits.max_extracted_files:
                    raise ValidationAppError("Archive contains too many files.")
                if extracted > limits.max_extracted_bytes:
                    raise ValidationAppError("Extracted archive exceeds size limits.")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
    except zipfile.BadZipFile as exc:
        shutil.rmtree(root, ignore_errors=True)
        raise ValidationAppError("Invalid ZIP archive.") from exc
    except Exception:
        shutil.rmtree(root, ignore_errors=True)
        raise

    # If archive has a single top-level directory, use it as source root.
    children = [path for path in source_root.iterdir()]
    if len(children) == 1 and children[0].is_dir():
        source_root = children[0]

    return Workspace(root=root, source_root=source_root)
