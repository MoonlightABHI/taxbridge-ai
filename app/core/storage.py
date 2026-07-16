from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from cryptography.fernet import Fernet
from fastapi import UploadFile

from app.core.config import settings

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def _key_path() -> Path:
    return settings.data_dir / ".local_fernet_key"


def get_file_cipher() -> Fernet:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    key = settings.file_encryption_key.strip()
    if not key:
        path = _key_path()
        if path.exists():
            key = path.read_text().strip()
        else:
            key = Fernet.generate_key().decode("ascii")
            path.write_text(key)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
    return Fernet(key.encode("ascii"))


def sanitize_filename(name: str) -> str:
    base = os.path.basename(name or "upload.bin")
    return _SAFE_NAME.sub("_", base).strip("._") or "upload.bin"


def client_upload_dir(client_id: int) -> Path:
    path = settings.data_dir / "uploads" / str(client_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


async def save_upload(upload: UploadFile, client_id: int) -> dict:
    raw = await upload.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw) > max_bytes:
        raise ValueError(f"Upload exceeds {settings.max_upload_mb} MB limit")
    digest = hashlib.sha256(raw).hexdigest()
    filename = sanitize_filename(upload.filename or "upload.bin")
    encrypted_name = f"{uuid4().hex}_{filename}.enc"
    path = client_upload_dir(client_id) / encrypted_name
    token = get_file_cipher().encrypt(raw)
    path.write_bytes(token)
    return {
        "raw_bytes": raw,
        "encrypted_path": str(path),
        "sha256": digest,
        "size_bytes": len(raw),
        "original_filename": filename,
        "content_type": upload.content_type or "application/octet-stream",
    }


def save_bytes(filename: str, raw: bytes, client_id: int, content_type: str = "application/octet-stream") -> dict:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw) > max_bytes:
        raise ValueError(f"Upload exceeds {settings.max_upload_mb} MB limit")
    digest = hashlib.sha256(raw).hexdigest()
    safe = sanitize_filename(filename)
    encrypted_name = f"{uuid4().hex}_{safe}.enc"
    path = client_upload_dir(client_id) / encrypted_name
    token = get_file_cipher().encrypt(raw)
    path.write_bytes(token)
    return {
        "raw_bytes": raw,
        "encrypted_path": str(path),
        "sha256": digest,
        "size_bytes": len(raw),
        "original_filename": safe,
        "content_type": content_type,
    }


def read_encrypted_file(path: str | Path) -> bytes:
    token = Path(path).read_bytes()
    return get_file_cipher().decrypt(token)


def delete_encrypted_file(path: str | Path) -> None:
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass
