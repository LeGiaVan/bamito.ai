from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from app.config import settings

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db() -> Database:
    return get_client()[settings.mongo_db]


def courts() -> Collection:
    return get_db()["courts"]


def clips() -> Collection:
    return get_db()["clips"]


def venues() -> Collection:
    return get_db()["venues"]


def agents() -> Collection:
    return get_db()["agents"]


def alerts() -> Collection:
    return get_db()["alerts"]


def audio_peaks() -> Collection:
    return get_db()["audio_peaks"]


def audio_peak_scans() -> Collection:
    return get_db()["audio_peak_scans"]


def seed_courts() -> None:
    now = datetime.now(timezone.utc)
    rows = [
        {
            "court_id": "court_1",
            "name": "Sân 1",
            "sport": "badminton",
            "stream_token": settings.dev_court_1_token,
        },
        {
            "court_id": "court_2",
            "name": "Sân 2",
            "sport": "pickleball",
            "stream_token": settings.dev_court_2_token,
        },
        {
            "court_id": "court_3",
            "name": "Sân 3",
            "sport": "badminton",
            "stream_token": settings.dev_court_3_token,
        },
    ]
    for row in rows:
        courts().update_one(
            {"court_id": row["court_id"]},
            {"$set": {**row, "updated_at": now}, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )
    courts().create_index("court_id", unique=True)
    courts().create_index("stream_token", unique=True)
    clips().create_index("clip_id", unique=True)
    venues().update_one(
        {"setup_token": settings.setup_token},
        {
            "$set": {
                "name": settings.venue_name,
                "setup_token": settings.setup_token,
                "srt_host": settings.srt_public_host,
                "srt_port": settings.srt_public_port,
                "open_hour": settings.venue_open_hour,
                "close_hour": settings.venue_close_hour,
                "timezone": settings.venue_timezone,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    venues().create_index("setup_token", unique=True)
    agents().create_index("setup_token")
    alerts().create_index("created_at")
    ttl = settings.buffer_seconds + 120
    audio_peaks().create_index([("court_id", 1), ("t", 1)], unique=True)
    audio_peaks().create_index("created_at", expireAfterSeconds=ttl)
    audio_peak_scans().create_index([("court_id", 1), ("segment", 1)], unique=True)
    audio_peak_scans().create_index("created_at", expireAfterSeconds=ttl)


def find_court(court_id: str) -> dict | None:
    return courts().find_one({"court_id": court_id}, {"_id": 0})


def court_by_token(token: str) -> dict | None:
    if not token:
        return None
    return courts().find_one({"stream_token": token}, {"_id": 0})
