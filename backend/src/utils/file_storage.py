from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional


UPLOAD_ROOT = Path(
    os.getenv("IFSI_UPLOAD_DIR", "uploads")
).resolve()

COVERS_DIR = UPLOAD_ROOT / "covers"
PDF_DIR = UPLOAD_ROOT / "pdf"
COURSE_MEDIA_DIR = UPLOAD_ROOT / "course-media"


ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}


def ensure_upload_dirs() -> None:
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    COURSE_MEDIA_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_filename(filename: Optional[str], fallback: str = "file") -> str:
    raw = (filename or fallback).strip().lower()

    raw = raw.replace("\\", "-").replace("/", "-")
    raw = re.sub(r"[^a-z0-9._-]+", "-", raw)
    raw = re.sub(r"-{2,}", "-", raw)

    cleaned = raw.strip("-._")

    return cleaned or fallback


def build_storage_key(
    *,
    folder: str,
    filename: str,
    checksum_md5: str,
) -> str:
    safe_name = sanitize_filename(filename)
    safe_folder = folder.strip("/")

    return f"{safe_folder}/{checksum_md5[:12]}-{safe_name}"


def persist_file_bytes(
    *,
    storage_key: str,
    file_bytes: bytes,
) -> Path:
    if not storage_key:
        raise ValueError("storage_key manquant.")

    if not file_bytes:
        raise ValueError("Le fichier est vide.")

    relative_key = storage_key.lstrip("/")
    target_path = UPLOAD_ROOT / relative_key

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(file_bytes)

    return target_path


def build_public_asset_url(storage_key: Optional[str]) -> Optional[str]:
    if not storage_key:
        return None

    if storage_key.startswith("http://") or storage_key.startswith("https://"):
        return storage_key

    normalized = storage_key.lstrip("/")

    return f"/assets/{normalized}"