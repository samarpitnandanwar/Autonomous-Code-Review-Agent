"""Durable review source storage abstraction."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from urllib.parse import unquote

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.review_engine.discovery import DiscoveredFile
from app.review_engine.languages import detect_language
from app.storage import StorageBackend, get_storage_backend


def sanitize_review_relative_path(raw_path: str) -> str:
    """Normalize and reject path traversal / absolute paths."""
    original = raw_path or ""
    decoded = unquote(original).replace("\\", "/")
    # Decode repeatedly to catch double-encoded traversal (%252e%252e).
    for _ in range(3):
        again = unquote(decoded)
        if again == decoded:
            break
        decoded = again.replace("\\", "/")
    while "//" in decoded:
        decoded = decoded.replace("//", "/")
    # Reject absolute forms before stripping separators.
    if (
        decoded.startswith("/")
        or decoded.startswith("~")
        or original.startswith("/")
        or original.startswith("\\")
        or (len(decoded) >= 2 and decoded[1] == ":")
    ):
        raise ValidationAppError("Absolute paths are not allowed.")
    cleaned = decoded.lstrip("/")
    if not cleaned:
        raise ValidationAppError("File path is required.")
    parts = [part for part in cleaned.split("/") if part not in ("", ".")]
    if not parts:
        raise ValidationAppError("File path is required.")
    if any(part == ".." for part in parts):
        raise ValidationAppError("Path traversal is not allowed.")
    return "/".join(parts)


def build_review_file_key(project_id: str, review_id: str, relative_path: str) -> str:
    cleaned = sanitize_review_relative_path(relative_path)
    return f"projects/{project_id}/reviews/{review_id}/files/{cleaned}"


class ReviewSourceStorage:
    """Persist and retrieve review source files outside worker temp dirs."""

    def __init__(self, storage: StorageBackend | None = None) -> None:
        self.storage = storage or get_storage_backend()
        self.max_file_bytes = get_settings().max_review_file_size

    def save_file(self, project_id: str, review_id: str, relative_path: str, content: bytes) -> str:
        if len(content) > self.max_file_bytes:
            raise ValidationAppError("Source file exceeds the maximum allowed size.")
        key = build_review_file_key(project_id, review_id, relative_path)
        self.storage.upload(key, BytesIO(content), content_type="text/plain")
        return key

    def get_file(self, project_id: str, review_id: str, relative_path: str) -> bytes:
        key = build_review_file_key(project_id, review_id, relative_path)
        if not self.storage.exists(key):
            raise NotFoundError("File not found.")
        return self.storage.download(key)

    def exists(self, project_id: str, review_id: str, relative_path: str) -> bool:
        key = build_review_file_key(project_id, review_id, relative_path)
        return self.storage.exists(key)

    def delete_review_source(self, project_id: str, review_id: str) -> None:
        root = (
            Path(getattr(self.storage, "root"))
            / "projects"
            / project_id
            / "reviews"
            / review_id
        )
        if root.exists():
            import shutil

            shutil.rmtree(root, ignore_errors=True)

    def snapshot_discovered_files(
        self,
        *,
        project_id: str,
        review_id: str,
        files: list[DiscoveredFile],
    ) -> list[dict]:
        manifest: list[dict] = []
        for item in files:
            try:
                content = item.path.read_bytes()
            except OSError:
                continue
            if len(content) > self.max_file_bytes:
                continue
            self.save_file(project_id, review_id, item.relative_path, content)
            language = detect_language(item.relative_path)
            try:
                text = content.decode("utf-8")
                line_count = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            except UnicodeDecodeError:
                line_count = 0
            manifest.append(
                {
                    "path": item.relative_path,
                    "language": language,
                    "size": len(content),
                    "line_count": line_count,
                }
            )
        return manifest
