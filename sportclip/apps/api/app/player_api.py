from datetime import datetime, timezone
from http.cookiejar import CookieJar, DefaultCookiePolicy
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener

from fastapi import APIRouter, HTTPException, Request as HttpRequest
from fastapi.responses import FileResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from app.buffer import available_window, iso_to_epoch, select_segments
from app.clips import ClipError, cut_and_watermark
from app.config import settings
from app.db import agents, clips, find_court
from app.dvr import m3u8_for_court
from app.peaks import peaks_for_session

router = APIRouter(prefix="/api/v1/player", tags=["player"])


class PlayerClipIn(BaseModel):
    duration: int = Field(default=20, ge=15, le=30)
    start: datetime | None = None
    start_offset: int | None = Field(default=None, le=0)


def _court_or_404(court_id: str) -> dict:
    court = find_court(court_id)
    if not court:
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    return court


def _camera_online(court_id: str) -> bool:
    window = available_window(court_id)
    if window and (datetime.now(timezone.utc).timestamp() - window[1]) < 20:
        return True
    for agent in agents().find({}):
        for row in agent.get("courts") or []:
            if row.get("court_id") == court_id and row.get("online"):
                last = agent.get("last_heartbeat")
                if last is None:
                    continue
                ts = last.replace(tzinfo=timezone.utc).timestamp() if last.tzinfo is None else last.timestamp()
                if datetime.now(timezone.utc).timestamp() - ts < 90:
                    return True
    return False


@router.get("/{court_id}/session")
def session(court_id: str):
    court = _court_or_404(court_id)
    window = available_window(court_id)
    live = _camera_online(court_id)
    hls = f"/api/v1/player/{court_id}/live/index.m3u8" if live else None
    buf = None
    suggestions = []
    peaks = []
    if window:
        max_rewind = int(max(0, window[1] - window[0]))
        buf = {
            "start": datetime.fromtimestamp(window[0], timezone.utc).isoformat(),
            "end": datetime.fromtimestamp(window[1], timezone.utc).isoformat(),
            "max_rewind_seconds": max_rewind,
        }
        for label, offset, hint in (
            ("Vừa rồi", -20, "20 giây gần nhất"),
            ("1 phút", -60, "Khoảng 1 phút trước"),
            ("5 phút", -300, "Khoảng 5 phút trước"),
            ("10 phút", -600, "Khoảng 10 phút trước"),
        ):
            if max_rewind >= abs(offset):
                suggestions.append({"label": label, "offset": offset, "hint": hint})
        peaks = peaks_for_session(court_id, window)
    return {
        "venue": settings.venue_name,
        "court": {
            "id": court["court_id"],
            "name": court.get("name") or court["court_id"],
            "sport": court.get("sport") or "",
            "live": live,
        },
        "hls_url": hls,
        "dvr_url": f"/api/v1/player/{court_id}/dvr.m3u8",
        "window": buf,
        "clip_min": settings.clip_min_seconds,
        "clip_max": settings.clip_max_seconds,
        "clip_default": 20,
        "suggestions": suggestions,
        "peaks": peaks,
        "peak_after_seconds": settings.peak_after_seconds,
    }


def _rewrite_playlist(body: str, prefix: str) -> str:
    lines = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            if "URI=" in line:
                line = line.replace('URI="', f'URI="{prefix}')
            lines.append(line)
            continue
        if stripped.startswith("http://") or stripped.startswith("https://"):
            name = stripped.rsplit("/", 1)[-1]
        elif stripped.startswith("/"):
            name = stripped.rsplit("/", 1)[-1]
        else:
            name = stripped
        if name.startswith(prefix):
            lines.append(name)
        else:
            lines.append(prefix + name)
    return "\n".join(lines) + "\n"


class _AllowInsecureCookies(DefaultCookiePolicy):
    def return_ok_secure(self, cookie, request):
        return True

    def set_ok_secure(self, cookie, request):
        return True


_opener = build_opener(HTTPCookieProcessor(CookieJar(policy=_AllowInsecureCookies())))
_HLS_HDR = {"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"}


@router.get("/{court_id}/live/{path:path}")
def live_proxy(court_id: str, path: str, request: HttpRequest):
    court = _court_or_404(court_id)
    if ".." in path or path.startswith("/"):
        raise HTTPException(status_code=400, detail="invalid path")
    token = court["stream_token"]
    target = urljoin(settings.mtx_internal_base.rstrip("/") + "/", f"{court_id}/{path}")
    query = {key: value for key, value in request.query_params.multi_items()}
    query.pop("cookieCheck", None)
    query["user"] = "player"
    query["pass"] = token
    target = f"{target}?{urlencode(query)}"
    try:
        with _opener.open(Request(target), timeout=8) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type") or "application/octet-stream"
    except HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Không lấy được live.") from exc
    except URLError as exc:
        raise HTTPException(status_code=502, detail="Camera live không tới được.") from exc
    if path.endswith(".m3u8") or raw[:8].startswith(b"#EXTM3U"):
        prefix = f"/api/v1/player/{court_id}/live/"
        text = _rewrite_playlist(raw.decode("utf-8", errors="replace"), prefix)
        return PlainTextResponse(text, media_type="application/vnd.apple.mpegurl", headers=_HLS_HDR)
    return Response(content=raw, media_type=ctype, headers=_HLS_HDR)


@router.get("/{court_id}/dvr.m3u8")
def dvr_playlist(court_id: str):
    _court_or_404(court_id)
    body = m3u8_for_court(court_id, f"/api/v1/player/{court_id}/seg")
    return PlainTextResponse(body, media_type="application/vnd.apple.mpegurl", headers=_HLS_HDR)


@router.get("/{court_id}/seg/{name}")
def dvr_segment(court_id: str, name: str):
    _court_or_404(court_id)
    if "/" in name or "\\" in name or ".." in name:
        raise HTTPException(status_code=400, detail="Tên segment không hợp lệ.")
    path = Path(settings.recordings_dir) / court_id / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Hết đoạn này.")
    return FileResponse(path, media_type="video/mp2t")


@router.post("/{court_id}/clips")
def player_clip(court_id: str, body: PlayerClipIn):
    court = _court_or_404(court_id)
    window = available_window(court_id)
    if not window:
        raise HTTPException(status_code=400, detail="Chưa có video trong 30 phút gần nhất.")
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
        raise HTTPException(status_code=400, detail="Khung giờ cắt không hợp lệ.")
    files = select_segments(court_id, start, end)
    try:
        filename, path, timing = cut_and_watermark(files, duration=int(end - start))
    except ClipError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    clip_id = Path(filename).stem
    now = datetime.now(timezone.utc)
    clips().insert_one(
        {
            "clip_id": clip_id,
            "court_id": court_id,
            "filename": filename,
            "start": datetime.fromtimestamp(start, timezone.utc),
            "end": datetime.fromtimestamp(end, timezone.utc),
            "duration": int(end - start),
            "bytes": path.stat().st_size,
            "timing": timing,
            "created_at": now,
            "source": "player",
        }
    )
    return {
        "clip_id": clip_id,
        "download_url": f"/api/v1/clips/{clip_id}/file",
        "filename": filename,
        "duration": int(end - start),
        "timing": timing,
    }
