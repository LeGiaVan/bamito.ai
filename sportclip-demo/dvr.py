import time
from datetime import datetime
from pathlib import Path

from config import settings

SPORT_LABEL = {
    "badminton": "Cầu lông",
    "pickleball": "Pickleball",
}


def now_local() -> datetime:
    return datetime.now()


def playlist_path(stream_path: str) -> Path:
    return Path(settings.recordings_dir) / stream_path / "index.m3u8"


def camera_online(stream_path: str) -> bool:
    path = playlist_path(stream_path)
    if path.exists():
        return time.time() - path.stat().st_mtime < 20
    nested = Path(settings.recordings_dir) / stream_path
    ts_files = list(nested.glob("seg_*.ts")) if nested.is_dir() else []
    if ts_files:
        latest = max(p.stat().st_mtime for p in ts_files)
        return time.time() - latest < 20
    if stream_path == "court_1":
        mp4 = list(Path(settings.recordings_dir).glob("seg_*.mp4"))
        if mp4:
            return time.time() - max(p.stat().st_mtime for p in mp4) < 25
    return False


def dvr_url(host: str, stream_path: str) -> str | None:
    if playlist_path(stream_path).exists():
        return f"/media/{stream_path}/index.m3u8"
    if stream_path == "court_1":
        return f"http://{host}:8888/{stream_path}/index.m3u8?cookieCheck=1"
    return None
