from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.db import agents, courts, venues
from app.origin import on_huggingface, public_origin

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


class ActivateIn(BaseModel):
    setup_token: str


class HeartbeatCourt(BaseModel):
    court_id: str
    online: bool = False
    error: str = ""


class HeartbeatIn(BaseModel):
    setup_token: str
    hostname: str = ""
    courts: list[HeartbeatCourt] = Field(default_factory=list)
    uptime_s: int = 0


def _venue(token: str) -> dict:
    row = venues().find_one({"setup_token": token}, {"_id": 0})
    if not row:
        raise HTTPException(status_code=401, detail="Setup Token không đúng.")
    return row


@router.post("/activate")
def activate(body: ActivateIn):
    venue = _venue(body.setup_token.strip())
    court_rows = list(courts().find({}, {"_id": 0}))
    origin = public_origin()
    hf = on_huggingface()
    srt_host = "" if hf else (venue.get("srt_host") or settings.srt_public_host)
    srt_port = 0 if hf else (venue.get("srt_port") or settings.srt_public_port)
    ingest_url = f"{origin}/api/v1/ingest" if hf and origin else ""
    return {
        "venue_name": venue.get("name") or settings.venue_name,
        "setup_token": body.setup_token.strip(),
        "srt_host": srt_host,
        "srt_port": srt_port,
        "ingest_url": ingest_url,
        "cloudflared_token": venue.get("cloudflared_token") or "",
        "open_hour": venue.get("open_hour", settings.venue_open_hour),
        "close_hour": venue.get("close_hour", settings.venue_close_hour),
        "timezone": venue.get("timezone") or settings.venue_timezone,
        "courts": [
            {
                "court_id": c["court_id"],
                "name": c.get("name") or c["court_id"],
                "sport": c.get("sport") or "",
                "stream_token": c["stream_token"],
            }
            for c in court_rows
        ],
    }


@router.post("/heartbeat")
def heartbeat(body: HeartbeatIn):
    _venue(body.setup_token.strip())
    now = datetime.now(timezone.utc)
    agents().update_one(
        {"setup_token": body.setup_token.strip(), "hostname": body.hostname or "unknown"},
        {
            "$set": {
                "setup_token": body.setup_token.strip(),
                "hostname": body.hostname or "unknown",
                "venue_name": settings.venue_name,
                "courts": [c.model_dump() for c in body.courts],
                "uptime_s": body.uptime_s,
                "last_heartbeat": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    return {"ok": True, "server_time": now.isoformat()}


@router.get("/status")
def status(setup_token: str):
    _venue(setup_token)
    rows = list(
        agents().find({"setup_token": setup_token}, {"_id": 0})
    )
    return {"agents": rows}
