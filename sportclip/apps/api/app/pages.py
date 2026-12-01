from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.config import settings
from app.db import find_court

router = APIRouter()
WEB = Path(__file__).parent / "web"


def _html(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


@router.get("/", response_class=HTMLResponse)
def home():
    return _html("home.html")


@router.get("/admin", response_class=HTMLResponse)
def admin():
    return _html("admin.html")


@router.get("/c/{court_id}", response_class=HTMLResponse)
def player(court_id: str):
    if not find_court(court_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    return _html("player.html")


@router.get("/download/SportClip-Setup.exe")
def download_exe():
    path = Path(settings.exe_dir) / "SportClip-Setup.exe"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Chưa có file cài. Build agent trước.")
    return FileResponse(
        path,
        media_type="application/vnd.microsoft.portable-executable",
        filename="SportClip-Setup.exe",
    )
