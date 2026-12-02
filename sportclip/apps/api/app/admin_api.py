from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.buffer import available_window
from app.config import settings
from app.db import agents, clips, courts, find_court
from app.origin import on_huggingface, public_origin
from app.player_api import _camera_online

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
COOKIE = "sportclip_admin"


def _player_origin(request: Request) -> str:
    base = public_origin()
    if base.startswith("http://") or base.startswith("https://"):
        return base
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    host = request.headers.get("x-forwarded-host") or request.headers.get("host")
    if host:
        return f"{proto}://{host}".rstrip("/")
    return str(request.base_url).rstrip("/")


def _sign() -> str:
    exp = int(datetime.now().timestamp()) + 7 * 24 * 3600
    payload = f"admin.{exp}"
    sig = hmac.new(settings.admin_password.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def admin_ok(request: Request) -> bool:
    token = request.cookies.get(COOKIE, "")
    parts = token.rsplit(".", 1)
    if len(parts) != 2:
        return False
    payload, sig = parts
    expected = hmac.new(settings.admin_password.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    try:
        role, exp = payload.split(".", 1)
        return role == "admin" and int(exp) > datetime.now().timestamp()
    except ValueError:
        return False


def require_admin(request: Request) -> None:
    if not admin_ok(request):
        raise HTTPException(status_code=401, detail="Cần đăng nhập quản lý.")


class LoginIn(BaseModel):
    password: str


class CourtIn(BaseModel):
    name: str
    court_id: str = Field(pattern=r"^[a-z0-9_-]{2,40}$")
    sport: str = Field(pattern=r"^(badminton|pickleball)$")


@router.post("/login")
def login(body: LoginIn, response: Response):
    if not hmac.compare_digest(body.password, settings.admin_password):
        raise HTTPException(status_code=401, detail="Sai mật khẩu.")
    response.set_cookie(
        COOKIE,
        _sign(),
        httponly=True,
        samesite="lax",
        secure=on_huggingface(),
        max_age=7 * 24 * 3600,
    )
    return {"ok": True, "venue": settings.venue_name}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    require_admin(request)
    return {
        "ok": True,
        "venue": settings.venue_name,
        "setup_token": settings.setup_token,
        "srt_host": settings.srt_public_host,
        "srt_port": settings.srt_public_port,
        "public_base": public_origin() or settings.public_base.rstrip("/"),
        "exe_ready": Path(settings.exe_dir).joinpath("SportClip-Setup.exe").is_file(),
    }


@router.get("/courts")
def list_courts(request: Request):
    require_admin(request)
    out = []
    for court in courts().find({}, {"_id": 0}):
        cid = court["court_id"]
        window = available_window(cid)
        clip_n = clips().count_documents({"court_id": cid})
        out.append(
            {
                "court_id": cid,
                "name": court.get("name") or cid,
                "sport": court.get("sport") or "",
                "live": _camera_online(cid),
                "player_url": f"{_player_origin(request)}/c/{cid}",
                "qr_url": f"{_player_origin(request)}/c/{cid}",
                "clip_count": clip_n,
                "buffer_seconds": int(window[1] - window[0]) if window else 0,
            }
        )
    return out


@router.post("/courts")
def create_court(body: CourtIn, request: Request):
    require_admin(request)
    if find_court(body.court_id):
        raise HTTPException(status_code=400, detail="court_id đã tồn tại.")
    now = datetime.now(timezone.utc)
    doc = {
        "court_id": body.court_id.strip(),
        "name": body.name.strip(),
        "sport": body.sport,
        "stream_token": secrets.token_urlsafe(18),
        "created_at": now,
        "updated_at": now,
    }
    courts().insert_one(doc)
    doc.pop("_id", None)
    return {"court_id": doc["court_id"], "name": doc["name"], "sport": doc["sport"]}


@router.get("/stats")
def stats(request: Request):
    require_admin(request)
    day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today = clips().count_documents({"created_at": {"$gte": day_start}})
    total = clips().count_documents({})
    hb = list(agents().find({}, {"_id": 0, "hostname": 1, "last_heartbeat": 1, "courts": 1}))
    return {"clips_today": today, "clips_total": total, "agents": hb}


@router.get("/heartbeat")
def heartbeat(request: Request):
    require_admin(request)
    return list(agents().find({}, {"_id": 0}))
