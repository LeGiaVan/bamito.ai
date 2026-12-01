from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.config import settings
from app.db import agents, alerts
from app.telegram import send_alert

_stop = threading.Event()


def venue_is_open(now: datetime | None = None) -> bool:
    tz = ZoneInfo(settings.venue_timezone)
    local = (now or datetime.now(timezone.utc)).astimezone(tz)
    return settings.venue_open_hour <= local.hour < settings.venue_close_hour


def check_once() -> None:
    if not venue_is_open():
        return
    now = datetime.now(timezone.utc)
    stale_before = now.timestamp() - settings.heartbeat_stale_seconds
    for agent in agents().find({}):
        last = agent.get("last_heartbeat")
        if last is None:
            continue
        last_ts = last.replace(tzinfo=timezone.utc).timestamp() if last.tzinfo is None else last.timestamp()
        if last_ts > stale_before:
            agents().update_one({"_id": agent["_id"]}, {"$set": {"stale_alerted_at": None}})
            continue
        last_alert = agent.get("stale_alerted_at")
        if last_alert is not None:
            alert_ts = last_alert.replace(tzinfo=timezone.utc).timestamp() if last_alert.tzinfo is None else last_alert.timestamp()
            if now.timestamp() - alert_ts < 1800:
                continue
        text = (
            f"SportClip: mất heartbeat > 5 phút.\n"
            f"Venue: {agent.get('venue_name') or settings.venue_name}\n"
            f"Máy: {agent.get('hostname') or '?'}\n"
            f"Heartbeat cuối: {last}"
        )
        result = send_alert(text)
        alerts().insert_one(
            {
                "type": "heartbeat_stale",
                "hostname": agent.get("hostname"),
                "setup_token": agent.get("setup_token"),
                "text": text,
                "telegram": result,
                "created_at": now,
            }
        )
        agents().update_one({"_id": agent["_id"]}, {"$set": {"stale_alerted_at": now}})


def loop() -> None:
    while not _stop.wait(30):
        try:
            check_once()
        except Exception:
            continue


def start() -> None:
    thread = threading.Thread(target=loop, name="sportclip-watchdog", daemon=True)
    thread.start()
