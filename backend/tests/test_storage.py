"""Storage backend unit tests (local; no cloud credentials required)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest

from app.storage import LocalStorageBackend, sanitize_storage_key


def test_sanitize_rejects_traversal() -> None:
    with pytest.raises(ValueError):
        sanitize_storage_key("../etc/passwd")
    with pytest.raises(ValueError):
        sanitize_storage_key("a/../../b")


def test_local_upload_download_list_delete(tmp_path: Path) -> None:
    storage = LocalStorageBackend(root=tmp_path / "store")
    key = storage.upload(
        "projects/p1/uploads/file.zip",
        BytesIO(b"hello-zip"),
        content_type="application/zip",
    )
    assert key == "projects/p1/uploads/file.zip"
    assert storage.exists(key)
    assert storage.download(key) == b"hello-zip"
    listed = storage.list_keys("projects/p1/uploads")
    assert key in listed
    assert storage.latest_key("projects/p1/uploads/") == key
    storage.delete(key)
    assert not storage.exists(key)


def test_delete_prefix(tmp_path: Path) -> None:
    storage = LocalStorageBackend(root=tmp_path / "store")
    storage.upload("projects/p1/reviews/r1/files/a.py", BytesIO(b"a"))
    storage.upload("projects/p1/reviews/r1/files/b.py", BytesIO(b"b"))
    storage.upload("projects/p1/reviews/r2/files/c.py", BytesIO(b"c"))
    deleted = storage.delete_prefix("projects/p1/reviews/r1/")
    assert deleted == 2
    assert storage.exists("projects/p1/reviews/r2/files/c.py")
