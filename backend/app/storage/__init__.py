"""File storage abstraction (local now, object storage later)."""

from __future__ import annotations

import abc
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.core.config import get_settings


class StorageBackend(abc.ABC):
    """Provider-agnostic blob storage interface."""

    @abc.abstractmethod
    def upload(self, key: str, data: BinaryIO, *, content_type: str | None = None) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def download(self, key: str) -> bytes:
        raise NotImplementedError

    @abc.abstractmethod
    def delete(self, key: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def exists(self, key: str) -> bool:
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    """Isolated local filesystem storage for development."""

    def __init__(self, root: Path | None = None) -> None:
        settings = get_settings()
        self.root = Path(root or settings.upload_storage_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, key: str) -> Path:
        # Reject path traversal in keys.
        cleaned = key.replace("\\", "/").lstrip("/")
        if ".." in cleaned.split("/"):
            raise ValueError("Invalid storage key.")
        path = (self.root / cleaned).resolve()
        if not str(path).startswith(str(self.root)):
            raise ValueError("Invalid storage key.")
        return path

    def upload(self, key: str, data: BinaryIO, *, content_type: str | None = None) -> str:
        path = self._path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.read())
        return key

    def download(self, key: str) -> bytes:
        path = self._path_for(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        return path.read_bytes()

    def delete(self, key: str) -> None:
        path = self._path_for(key)
        if path.is_file():
            path.unlink()

    def exists(self, key: str) -> bool:
        return self._path_for(key).is_file()


def build_upload_key(project_id: str, filename: str) -> str:
    safe_name = Path(filename).name.replace("..", "")
    return f"projects/{project_id}/uploads/{uuid4().hex}_{safe_name}"


def get_storage_backend() -> StorageBackend:
    return LocalStorageBackend()
