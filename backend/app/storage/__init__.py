"""Provider-agnostic blob storage (local + S3-compatible)."""

from __future__ import annotations

import abc
import logging
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.core.config import Settings, get_settings

logger = logging.getLogger("codeguardian.storage")


def sanitize_storage_key(key: str) -> str:
    """Normalize object keys and reject path traversal."""
    cleaned = key.replace("\\", "/").lstrip("/")
    while "//" in cleaned:
        cleaned = cleaned.replace("//", "/")
    parts = [part for part in cleaned.split("/") if part not in ("", ".")]
    if not parts:
        raise ValueError("Invalid storage key.")
    if any(part == ".." for part in parts):
        raise ValueError("Invalid storage key.")
    if any(part.startswith("/") or ":" in part for part in parts):
        raise ValueError("Invalid storage key.")
    return "/".join(parts)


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

    @abc.abstractmethod
    def list_keys(self, prefix: str) -> list[str]:
        raise NotImplementedError

    def delete_prefix(self, prefix: str) -> int:
        deleted = 0
        for key in self.list_keys(prefix):
            self.delete(key)
            deleted += 1
        return deleted

    def latest_key(self, prefix: str) -> str | None:
        keys = self.list_keys(prefix)
        if not keys:
            return None
        return sorted(keys)[-1]


class LocalStorageBackend(StorageBackend):
    """Isolated local filesystem storage for development and tests."""

    def __init__(self, root: Path | None = None) -> None:
        settings = get_settings()
        self.root = Path(root or settings.upload_storage_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, key: str) -> Path:
        cleaned = sanitize_storage_key(key)
        path = (self.root / cleaned).resolve()
        if not str(path).startswith(str(self.root)):
            raise ValueError("Invalid storage key.")
        return path

    def upload(self, key: str, data: BinaryIO, *, content_type: str | None = None) -> str:
        del content_type
        cleaned = sanitize_storage_key(key)
        path = self._path_for(cleaned)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.read())
        return cleaned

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

    def list_keys(self, prefix: str) -> list[str]:
        cleaned_prefix = sanitize_storage_key(prefix) if prefix.strip("/") else ""
        results: list[str] = []
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root).as_posix()
            if cleaned_prefix:
                if rel == cleaned_prefix or rel.startswith(cleaned_prefix.rstrip("/") + "/"):
                    results.append(rel)
            else:
                results.append(rel)
        return sorted(results)


class S3StorageBackend(StorageBackend):
    """S3-compatible object storage (AWS S3, Cloudflare R2, MinIO, etc.)."""

    def __init__(self, settings: Settings | None = None) -> None:
        import boto3
        from botocore.client import Config

        self.settings = settings or get_settings()
        if not self.settings.s3_bucket:
            raise RuntimeError("S3_BUCKET is required when STORAGE_BACKEND=s3.")
        if not self.settings.s3_access_key_id or not self.settings.s3_secret_access_key:
            raise RuntimeError(
                "S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY are required when STORAGE_BACKEND=s3."
            )

        client_kwargs: dict = {
            "service_name": "s3",
            "aws_access_key_id": self.settings.s3_access_key_id,
            "aws_secret_access_key": self.settings.s3_secret_access_key,
            "region_name": self.settings.s3_region or "auto",
        }
        if self.settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = self.settings.s3_endpoint_url
            client_kwargs["config"] = Config(signature_version="s3v4")

        self.client = boto3.client(**client_kwargs)
        self.bucket = self.settings.s3_bucket
        self.key_prefix = (self.settings.s3_key_prefix or "").strip("/")

    def _full_key(self, key: str) -> str:
        cleaned = sanitize_storage_key(key)
        if self.key_prefix:
            return f"{self.key_prefix}/{cleaned}"
        return cleaned

    def _strip_prefix(self, full_key: str) -> str:
        if self.key_prefix and full_key.startswith(self.key_prefix + "/"):
            return full_key[len(self.key_prefix) + 1 :]
        return full_key

    def upload(self, key: str, data: BinaryIO, *, content_type: str | None = None) -> str:
        cleaned = sanitize_storage_key(key)
        body = data.read()
        extra: dict = {}
        if content_type:
            extra["ContentType"] = content_type
        self.client.put_object(
            Bucket=self.bucket,
            Key=self._full_key(cleaned),
            Body=body,
            **extra,
        )
        return cleaned

    def download(self, key: str) -> bytes:
        cleaned = sanitize_storage_key(key)
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=self._full_key(cleaned))
        except self.client.exceptions.NoSuchKey as exc:
            raise FileNotFoundError(cleaned) from exc
        except Exception as exc:  # noqa: BLE001
            # botocore ClientError for missing keys varies by provider
            code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if code in {"NoSuchKey", "404", "NotFound"}:
                raise FileNotFoundError(cleaned) from exc
            raise
        return response["Body"].read()

    def delete(self, key: str) -> None:
        cleaned = sanitize_storage_key(key)
        self.client.delete_object(Bucket=self.bucket, Key=self._full_key(cleaned))

    def exists(self, key: str) -> bool:
        cleaned = sanitize_storage_key(key)
        try:
            self.client.head_object(Bucket=self.bucket, Key=self._full_key(cleaned))
            return True
        except Exception:  # noqa: BLE001
            return False

    def list_keys(self, prefix: str) -> list[str]:
        cleaned_prefix = sanitize_storage_key(prefix) if prefix.strip("/") else ""
        full_prefix = self._full_key(cleaned_prefix) if cleaned_prefix else (
            f"{self.key_prefix}/" if self.key_prefix else ""
        )
        keys: list[str] = []
        continuation: str | None = None
        while True:
            kwargs: dict = {"Bucket": self.bucket, "Prefix": full_prefix}
            if continuation:
                kwargs["ContinuationToken"] = continuation
            response = self.client.list_objects_v2(**kwargs)
            for item in response.get("Contents", []):
                keys.append(self._strip_prefix(item["Key"]))
            if not response.get("IsTruncated"):
                break
            continuation = response.get("NextContinuationToken")
        return sorted(keys)


def build_upload_key(project_id: str, filename: str) -> str:
    safe_name = Path(filename).name.replace("..", "").replace("/", "_")
    return f"projects/{sanitize_storage_key(project_id)}/uploads/{uuid4().hex}_{safe_name}"


def get_storage_backend(settings: Settings | None = None) -> StorageBackend:
    cfg = settings or get_settings()
    backend = (cfg.storage_backend or "local").strip().lower()
    if backend in {"s3", "r2", "minio"}:
        logger.info("storage.backend=s3 bucket_configured=%s", bool(cfg.s3_bucket))
        return S3StorageBackend(cfg)
    return LocalStorageBackend()


# Re-export BytesIO helper for callers that upload in-memory buffers.
__all__ = [
    "BytesIO",
    "LocalStorageBackend",
    "S3StorageBackend",
    "StorageBackend",
    "build_upload_key",
    "get_storage_backend",
    "sanitize_storage_key",
]
