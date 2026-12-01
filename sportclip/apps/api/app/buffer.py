from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings


@dataclass
class Segment:
    path: Path
    start: float
    end: float


def _parse_start(path: Path) -> float:
    stem = path.stem
    epoch = stem.split("-", 1)[0]
    try:
        return float(epoch)
    except ValueError:
        return path.stat().st_mtime - settings.segment_seconds


def list_segments(court_id: str) -> list[Segment]:
    folder = Path(settings.recordings_dir) / court_id
    if not folder.is_dir():
        return []
    now = time.time()
    out: list[Segment] = []
    for path in sorted(folder.glob("*.ts")):
        if path.stat().st_size < 200:
            continue
        if now - path.stat().st_mtime < 1.2:
            continue
        start = _parse_start(path)
        end = start + settings.segment_seconds
        if now - start > settings.buffer_seconds + 5:
            continue
        out.append(Segment(path=path, start=start, end=end))
    return out


def available_window(court_id: str) -> tuple[float, float] | None:
    segs = list_segments(court_id)
    if not segs:
        return None
    return segs[0].start, segs[-1].end


def select_segments(court_id: str, start: float, end: float) -> list[Path]:
    segs = list_segments(court_id)
    if not segs:
        return []
    chosen: list[Segment] = []
    for seg in segs:
        if seg.start < end and seg.end > start:
            chosen.append(seg)
    if not chosen:
        return []
    first_idx = segs.index(chosen[0])
    if first_idx > 0:
        chosen = [segs[first_idx - 1], *chosen]
    return [s.path for s in chosen]


def iso_to_epoch(value: datetime) -> float:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.timestamp()
