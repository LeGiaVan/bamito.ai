import hmac
import hashlib
import mimetypes
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from database import Base, SessionLocal, engine, get_db, migrate
from dvr import SPORT_LABEL, camera_online, dvr_url, now_local, playlist_path
from models import Court, PlaySession, Venue

mimetypes.add_type("application/vnd.apple.mpegurl", ".m3u8")
mimetypes.add_type("video/mp2t", ".ts")

app = FastAPI(title=settings.app_name)
Path("data").mkdir(exist_ok=True)
Path(settings.recordings_dir).mkdir(exist_ok=True)


def read_html(name: str) -> str:
    return Path("static", name).read_text(encoding="utf-8")


def sign_admin() -> str:
    exp = int(datetime.now().timestamp()) + 7 * 24 * 3600
    payload = f"admin.{exp}"
    sig = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def admin_ok(request: Request) -> bool:
    token = request.cookies.get("sportclip_admin", "")
    parts = token.rsplit(".", 1)
    if len(parts) != 2:
        return False
    payload, sig = parts
    expected = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    try:
        role, exp = payload.split(".", 1)
        return role == "admin" and int(exp) > datetime.now().timestamp()
    except ValueError:
        return False


def require_admin(request: Request):
    if not admin_ok(request):
        raise HTTPException(status_code=401, detail="Cần đăng nhập quản lý.")


def get_venue(db: Session) -> Venue:
    venue = db.scalar(select(Venue).limit(1))
    if not venue:
        raise HTTPException(status_code=500, detail="Chưa cấu hình sân.")
    return venue


def close_expired(db: Session, court_id: int, moment: datetime):
    rows = db.scalars(
        select(PlaySession).where(
            PlaySession.court_id == court_id,
            PlaySession.ended_at.is_(None),
            PlaySession.ends_at <= moment,
        )
    ).all()
    for row in rows:
        row.ended_at = row.ends_at
    if rows:
        db.commit()


def current_session(db: Session, court_id: int, moment: datetime) -> PlaySession | None:
    close_expired(db, court_id, moment)
    return db.scalar(
        select(PlaySession)
        .where(
            PlaySession.court_id == court_id,
            PlaySession.ended_at.is_(None),
            PlaySession.ends_at > moment,
        )
        .order_by(PlaySession.started_at.desc())
    )


def serialize_session(row: PlaySession | None, moment: datetime) -> dict | None:
    if not row:
        return None
    remaining = max(0, int((row.ends_at - moment).total_seconds()))
    elapsed = max(0, int((moment - row.started_at).total_seconds()))
    return {
        "id": row.id,
        "started_at": row.started_at.isoformat(timespec="seconds"),
        "ends_at": row.ends_at.isoformat(timespec="seconds"),
        "remaining_seconds": remaining,
        "elapsed_seconds": elapsed,
        "dvr_seconds": min(elapsed, settings.dvr_max_seconds),
    }


def serialize_court(court: Court, request: Request, db: Session, moment: datetime) -> dict:
    play = current_session(db, court.id, moment)
    media = dvr_url(request.url.hostname or "127.0.0.1", court.stream_path)
    return {
        "id": court.id,
        "name": court.name,
        "slug": court.slug,
        "sport": court.sport,
        "sport_label": SPORT_LABEL.get(court.sport, court.sport),
        "stream_path": court.stream_path,
        "live_camera": camera_online(court.stream_path),
        "player_url": f"/c/{court.slug}",
        "hls_url": media,
        "session": serialize_session(play, moment),
    }


def seed_if_empty():
    db = SessionLocal()
    try:
        if db.scalar(select(Court.id).limit(1)):
            return
        venue = Venue(name=settings.venue_name, session_minutes=settings.session_minutes)
        db.add(venue)
        db.flush()
        db.add_all(
            [
                Court(
                    venue_id=venue.id,
                    name="Sân 1",
                    slug="san-1",
                    sport="badminton",
                    stream_path="court_1",
                ),
                Court(
                    venue_id=venue.id,
                    name="Sân 2",
                    slug="san-2",
                    sport="pickleball",
                    stream_path="court_2",
                ),
            ]
        )
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    migrate()
    seed_if_empty()


@app.get("/media/{stream_path}/index.m3u8")
def media_playlist(stream_path: str):
    path = playlist_path(stream_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Chưa có luồng ghi.")
    return Response(
        content=path.read_bytes(),
        media_type="application/vnd.apple.mpegurl",
        headers={"Cache-Control": "no-cache, no-store"},
    )


app.mount("/media", StaticFiles(directory=settings.recordings_dir), name="media")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
def home():
    return read_html("home.html")


@app.get("/c/{slug}", response_class=HTMLResponse)
def player_page(slug: str, db: Session = Depends(get_db)):
    court = db.scalar(select(Court).where(Court.slug == slug, Court.active.is_(True)))
    if not court:
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    return read_html("player.html")


@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return read_html("admin.html")


class LoginBody(BaseModel):
    password: str


class CourtIn(BaseModel):
    name: str
    slug: str
    sport: str = Field(pattern="^(badminton|pickleball)$")
    stream_path: str


class SettingsIn(BaseModel):
    session_minutes: int = Field(ge=30, le=180)


@app.post("/api/admin/login")
def admin_login(body: LoginBody, response: Response):
    if not hmac.compare_digest(body.password, settings.admin_password):
        raise HTTPException(status_code=401, detail="Sai mật khẩu.")
    response.set_cookie(
        "sportclip_admin",
        sign_admin(),
        httponly=True,
        samesite="lax",
        max_age=7 * 24 * 3600,
    )
    return {"ok": True, "venue": settings.venue_name}


@app.post("/api/admin/logout")
def admin_logout(response: Response):
    response.delete_cookie("sportclip_admin")
    return {"ok": True}


@app.get("/api/admin/me")
def admin_me(request: Request, db: Session = Depends(get_db)):
    if not admin_ok(request):
        raise HTTPException(status_code=401, detail="Chưa đăng nhập.")
    venue = get_venue(db)
    return {"ok": True, "venue": venue.name, "session_minutes": venue.session_minutes}


@app.post("/api/admin/settings")
def admin_settings(body: SettingsIn, request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    venue = get_venue(db)
    venue.session_minutes = body.session_minutes
    db.commit()
    return {"ok": True, "session_minutes": venue.session_minutes}


@app.get("/api/admin/courts")
def admin_courts(request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    moment = now_local()
    courts = db.scalars(select(Court).where(Court.active.is_(True)).order_by(Court.id)).all()
    return [serialize_court(c, request, db, moment) for c in courts]


@app.post("/api/admin/courts")
def admin_create_court(body: CourtIn, request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    if db.scalar(select(Court).where(Court.slug == body.slug)):
        raise HTTPException(status_code=400, detail="Slug sân đã tồn tại.")
    venue = get_venue(db)
    court = Court(
        venue_id=venue.id,
        name=body.name.strip(),
        slug=body.slug.strip(),
        sport=body.sport,
        stream_path=body.stream_path.strip() or body.slug.strip(),
    )
    db.add(court)
    db.commit()
    db.refresh(court)
    return serialize_court(court, request, db, now_local())


@app.post("/api/admin/courts/{court_id}/end")
def admin_end_session(court_id: int, request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    moment = now_local()
    play = current_session(db, court_id, moment)
    if not play:
        raise HTTPException(status_code=404, detail="Sân không có phiên đang mở.")
    play.ended_at = moment
    play.ends_at = moment
    db.commit()
    return {"ok": True}


@app.get("/api/player/{slug}/session")
def player_session(slug: str, request: Request, db: Session = Depends(get_db)):
    court = db.scalar(select(Court).where(Court.slug == slug, Court.active.is_(True)))
    if not court:
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    venue = get_venue(db)
    moment = now_local()
    play = current_session(db, court.id, moment)
    court_data = serialize_court(court, request, db, moment)
    if play:
        return {
            "venue": venue.name,
            "court": court_data,
            "state": "live" if court_data["live_camera"] else "waiting",
            "session": court_data["session"],
            "session_minutes": venue.session_minutes,
            "dvr_max_seconds": settings.dvr_max_seconds,
            "message": "Tua lại tối đa 30 phút. Bấm LIVE để về hiện tại.",
        }
    return {
        "venue": venue.name,
        "court": court_data,
        "state": "idle",
        "session": None,
        "session_minutes": venue.session_minutes,
        "dvr_max_seconds": settings.dvr_max_seconds,
        "message": f"Bấm bắt đầu để mở giờ chơi {venue.session_minutes} phút cho cả nhóm.",
    }


@app.post("/api/player/{slug}/start")
def player_start(slug: str, request: Request, db: Session = Depends(get_db)):
    court = db.scalar(select(Court).where(Court.slug == slug, Court.active.is_(True)))
    if not court:
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    venue = get_venue(db)
    moment = now_local()
    play = current_session(db, court.id, moment)
    if not play:
        play = PlaySession(
            court_id=court.id,
            started_at=moment,
            ends_at=moment + timedelta(minutes=venue.session_minutes),
        )
        db.add(play)
        db.commit()
        db.refresh(play)
    return player_session(slug, request, db)


@app.get("/api/health")
def health():
    return {"ok": True, "service": settings.app_name}
