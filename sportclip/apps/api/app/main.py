from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.admin_api import router as admin_router
from app.agent_api import router as agent_router
from app.buffer import available_window, iso_to_epoch, select_segments
from app.clips import ClipError, cut_and_watermark
from app.config import settings
from app.db import clips, courts, find_court, seed_courts
from app.ingest_api import router as ingest_router
from app.logo import ensure_logo
from app.origin import apply_runtime_env
from app.pages import router as pages_router
from app.player_api import router as player_router
from app.peaks import start as start_peaks
from app.watchdog import start as start_watchdog

app = FastAPI(title="SportClip API", version="0.1.0")
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
app.include_router(pages_router)
app.include_router(agent_router)
app.include_router(ingest_router)
app.include_router(player_router)
app.include_router(admin_router)


@app.on_event("startup")
def startup() -> None:
    apply_runtime_env()
    Path(settings.recordings_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.clips_dir).mkdir(parents=True, exist_ok=True)
    seed_courts()
    ensure_logo()
    start_watchdog()
    start_peaks()


class ClipIn(BaseModel):
    court_id: str
    stream_token: str
    duration: int = Field(default=15, ge=15, le=30)
    start: datetime | None = None
    start_offset: int | None = Field(default=None, le=0)


class MediaMtxAuth(BaseModel):
    user: str = ""
    password: str = ""
    token: str = ""
    action: str = ""
    path: str = ""
    query: str = ""
    protocol: str = ""
    ip: str = ""


def _token_ok(court: dict, token: str) -> bool:
    return bool(token) and token == court.get("stream_token")


def _require_court(court_id: str, token: str) -> dict:
    court = find_court(court_id)
    if not court or not _token_ok(court, token):
        raise HTTPException(status_code=401, detail="Sai court_id hoặc stream_token.")
    return court


@app.get("/api/v1/health")
def health() -> dict:
    return {"ok": True, "service": "sportclip"}


@app.get("/api/v1/courts")
def list_courts() -> list[dict]:
    rows = []
    for court in courts().find({}, {"_id": 0, "stream_token": 0}):
        window = available_window(court["court_id"])
        rows.append(
            {
                **court,
                "hls_url": (
                    f"{settings.hls_public_base}/{court['court_id']}/index.m3u8"
                ),
                "buffer_start": datetime.fromtimestamp(window[0], timezone.utc).isoformat()
                if window
                else None,
                "buffer_end": datetime.fromtimestamp(window[1], timezone.utc).isoformat()
                if window
                else None,
            }
        )
    return rows


@app.post("/internal/mediamtx-auth")
def mediamtx_auth(body: MediaMtxAuth):
    if body.action in {"api", "metrics", "pprof"}:
        return {"ok": True}
    if not body.path:
        raise HTTPException(status_code=401, detail="missing path")
    court = find_court(body.path)
    token = body.password or body.token
    if not token and "pass=" in (body.query or ""):
        for part in body.query.split("&"):
            if part.startswith("pass="):
                token = part.split("=", 1)[1]
            elif part.startswith("token="):
                token = part.split("=", 1)[1]
    if not court or not token:
        raise HTTPException(status_code=401, detail="unauthorized")
    if not _token_ok(court, token):
        raise HTTPException(status_code=401, detail="unauthorized")
    return {"ok": True}


@app.post("/api/v1/clips")
def create_clip(body: ClipIn):
    _require_court(body.court_id, body.stream_token)
    window = available_window(body.court_id)
    if not window:
        raise HTTPException(
            status_code=400,
            detail="Chưa có buffer. Đẩy luồng SRT rồi đợi khoảng 6 giây.",
        )
    buf_start, buf_end = window
    if body.start is not None:
        start = iso_to_epoch(body.start)
    elif body.start_offset is not None:
        start = buf_end + body.start_offset
    else:
        start = buf_end - body.duration
    end = start + body.duration
    start = max(start, buf_start)
    end = min(end, buf_end)
    if end - start < 5:
        raise HTTPException(status_code=400, detail="Khung giờ cắt quá ngắn hoặc ngoài buffer 30 phút.")

    files = select_segments(body.court_id, start, end)
    try:
        filename, path, timing = cut_and_watermark(files, duration=int(end - start))
    except ClipError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    clip_id = Path(filename).stem
    now = datetime.now(timezone.utc)
    doc = {
        "clip_id": clip_id,
        "court_id": body.court_id,
        "filename": filename,
        "start": datetime.fromtimestamp(start, timezone.utc),
        "end": datetime.fromtimestamp(end, timezone.utc),
        "duration": int(end - start),
        "bytes": path.stat().st_size,
        "timing": timing,
        "created_at": now,
    }
    clips().insert_one(doc)
    return {
        "clip_id": clip_id,
        "court_id": body.court_id,
        "download_url": f"/api/v1/clips/{clip_id}/file",
        "filename": filename,
        "duration": doc["duration"],
        "bytes": doc["bytes"],
        "timing": timing,
        "start": doc["start"].isoformat(),
        "end": doc["end"].isoformat(),
    }


@app.get("/api/v1/clips/{clip_id}/file")
def download_clip(clip_id: str):
    doc = clips().find_one({"clip_id": clip_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Không tìm thấy clip.")
    path = Path(settings.clips_dir) / doc["filename"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="File clip đã bị xóa.")
    return FileResponse(path, media_type="video/mp4", filename=doc["filename"])
