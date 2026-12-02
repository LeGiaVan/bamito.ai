from __future__ import annotations

import os

from app.config import settings


def on_huggingface() -> bool:
    return bool((os.getenv("SPACE_HOST") or os.getenv("SPACE_ID") or "").strip())


def public_origin() -> str:
    host = (os.getenv("SPACE_HOST") or "").strip()
    if host:
        return f"https://{host}".rstrip("/")
    return (settings.public_base or "").rstrip("/")


def apply_runtime_env() -> None:
    if not on_huggingface():
        return
    settings.public_base = public_origin()
    settings.mongo_uri = os.getenv("MONGO_URI") or "mongodb://127.0.0.1:27017"
    settings.mtx_internal_base = os.getenv("MTX_INTERNAL_BASE") or "http://127.0.0.1:8888"
    settings.recordings_dir = os.getenv("RECORDINGS_DIR") or "/home/user/data/recordings"
    settings.clips_dir = os.getenv("CLIPS_DIR") or "/home/user/data/clips"
    settings.srt_public_host = ""
    settings.srt_public_port = 0
