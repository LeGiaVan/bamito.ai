from __future__ import annotations

import re
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from app.buffer import list_segments
from app.config import settings
from app.db import audio_peak_scans, audio_peaks, courts

_stop = threading.Event()
_PTS = re.compile(r"pts_time:([\d.]+)")
_RMS = re.compile(r"lavfi\.astats\.Overall\.RMS_level=(-inf|inf|-?\d+(?:\.\d+)?)")


def pick_peaks(
    candidates: list[tuple[float, float]],
    merge: float,
    limit: int,
) -> list[tuple[float, float]]:
    ranked = sorted(candidates, key=lambda row: row[1], reverse=True)
    chosen: list[tuple[float, float]] = []
    for t, rms in ranked:
        if any(abs(t - other) < merge for other, _ in chosen):
            continue
        chosen.append((t, rms))
        if len(chosen) >= limit:
            break
    return sorted(chosen, key=lambda row: row[0])


def parse_rms_log(text: str) -> list[tuple[float, float]]:
    samples: list[tuple[float, float]] = []
    pending_t: float | None = None
    for raw in text.splitlines():
        line = raw.strip()
        pts = _PTS.search(line)
        if pts:
            pending_t = float(pts.group(1))
            continue
        rms = _RMS.search(line)
        if not rms or pending_t is None:
            continue
        level = rms.group(1)
        pending_t, t = None, pending_t
        if level in {"inf", "-inf"}:
            continue
        samples.append((t, float(level)))
    return samples


def _run_astats(path: Path) -> list[tuple[float, float]] | None:
    n = max(1, int(16000 * settings.peak_window_seconds))
    with tempfile.NamedTemporaryFile(mode="w+", suffix=".txt", delete=False) as handle:
        log_path = Path(handle.name)
    try:
        filt = (
            f"aresample=16000,asetnsamples=n={n}:p=0,"
            "astats=metadata=1:reset=1,"
            f"ametadata=print:file={log_path.as_posix()}:key=lavfi.astats.Overall.RMS_level"
        )
        proc = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-i",
                str(path),
                "-vn",
                "-af",
                filt,
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        body = log_path.read_text(encoding="utf-8", errors="ignore")
        if not body:
            body = (proc.stdout or "") + "\n" + (proc.stderr or "")
        samples = parse_rms_log(body)
        if samples:
            return samples
        err = (proc.stderr or "").lower()
        if any(token in err for token in ("does not contain any stream", "no audio", "output file is empty")):
            return []
        if proc.returncode != 0:
            return None
        return []
    except (subprocess.TimeoutExpired, OSError, UnicodeError):
        return None
    finally:
        try:
            log_path.unlink(missing_ok=True)
        except OSError:
            pass


def _threshold(values: list[float]) -> float | None:
    usable = [v for v in values if v >= settings.peak_floor_db]
    if len(usable) < 16:
        return None
    usable.sort()
    n = len(usable) - 1
    idx = int(round(n * (settings.peak_percentile / 100)))
    pctl = usable[max(0, min(n, idx))]
    high = usable[max(0, min(n, int(round(n * 0.95))))]
    median = usable[len(usable) // 2]
    chosen = high if (pctl - median) < settings.peak_min_delta_db else pctl
    return max(chosen, settings.peak_floor_db)


def _court_samples(court_id: str, since: float) -> list[float]:
    values: list[float] = []
    for row in audio_peak_scans().find(
        {"court_id": court_id, "start": {"$gte": since}},
        {"samples": 1},
    ):
        for sample in row.get("samples") or []:
            rms = sample.get("r")
            if isinstance(rms, (int, float)):
                values.append(float(rms))
    return values


def _local_candidates(
    samples: list[tuple[float, float]],
    start: float,
    threshold: float,
) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    run: list[tuple[float, float]] = []

    def flush_run() -> None:
        if not run:
            return
        offset, rms = max(run, key=lambda row: row[1])
        out.append((start + offset, rms))
        run.clear()

    for offset, rms in samples:
        if rms >= threshold:
            run.append((offset, rms))
            continue
        flush_run()
    flush_run()
    return out


def _scanned_names(court_id: str) -> set[str]:
    return {
        row["segment"]
        for row in audio_peak_scans().find({"court_id": court_id}, {"segment": 1})
    }


def _mark_scanned(court_id: str, segment: str, start: float, samples: list[tuple[float, float]]) -> None:
    now = datetime.now(timezone.utc)
    audio_peak_scans().update_one(
        {"court_id": court_id, "segment": segment},
        {
            "$set": {
                "start": start,
                "samples": [{"o": round(offset, 3), "r": round(rms, 2)} for offset, rms in samples],
                "created_at": now,
            }
        },
        upsert=True,
    )


def _store_candidates(court_id: str, rows: list[tuple[float, float]]) -> None:
    now = datetime.now(timezone.utc)
    for t, rms in rows:
        audio_peaks().update_one(
            {"court_id": court_id, "t": round(t, 3)},
            {"$set": {"rms": round(rms, 2), "created_at": now}},
            upsert=True,
        )


def _prune(court_id: str, cutoff: float) -> None:
    audio_peaks().delete_many({"court_id": court_id, "t": {"$lt": cutoff}})
    audio_peak_scans().delete_many({"court_id": court_id, "start": {"$lt": cutoff}})


def rebuild_peaks(court_id: str, cutoff: float) -> None:
    values = _court_samples(court_id, cutoff)
    threshold = _threshold(values)
    if threshold is None:
        return
    candidates: list[tuple[float, float]] = []
    for row in audio_peak_scans().find({"court_id": court_id, "start": {"$gte": cutoff}}):
        samples = [
            (float(sample["o"]), float(sample["r"]))
            for sample in row.get("samples") or []
            if isinstance(sample.get("o"), (int, float)) and isinstance(sample.get("r"), (int, float))
        ]
        candidates.extend(_local_candidates(samples, float(row["start"]), threshold))
    audio_peaks().delete_many({"court_id": court_id})
    _store_candidates(court_id, candidates)


def scan_court(court_id: str, limit: int) -> int:
    segs = list_segments(court_id)
    if not segs:
        return 0
    cutoff = segs[0].start
    _prune(court_id, cutoff)
    done = _scanned_names(court_id)
    pending = [seg for seg in reversed(segs) if seg.path.name not in done]
    processed = 0
    for seg in pending[:limit]:
        samples = _run_astats(seg.path)
        if samples is None:
            continue
        _mark_scanned(court_id, seg.path.name, seg.start, samples)
        processed += 1
    rebuild_peaks(court_id, cutoff)
    return processed


def scan_once() -> None:
    ids = [row["court_id"] for row in courts().find({}, {"court_id": 1})]
    root = Path(settings.recordings_dir)
    if root.is_dir():
        for folder in root.iterdir():
            if folder.is_dir() and folder.name not in ids:
                ids.append(folder.name)
    batch = max(1, settings.peak_scan_batch)
    for court_id in ids:
        try:
            scan_court(court_id, batch)
        except Exception as exc:
            print(f"peaks {court_id}: {exc}", flush=True)


def peaks_for_session(court_id: str, window: tuple[float, float]) -> list[dict]:
    buf_start, buf_end = window
    raw = [
        (float(row["t"]), float(row["rms"]))
        for row in audio_peaks().find(
            {"court_id": court_id, "t": {"$gte": buf_start, "$lte": buf_end}},
            {"t": 1, "rms": 1},
        )
    ]
    chosen = pick_peaks(raw, settings.peak_merge_seconds, settings.peak_max_per_court)
    out = []
    for t, rms in chosen:
        out.append(
            {
                "t": datetime.fromtimestamp(t, timezone.utc).isoformat(),
                "offset": round(t - buf_end, 2),
                "rms": round(rms, 1),
            }
        )
    return out


def loop() -> None:
    while not _stop.wait(3):
        try:
            scan_once()
        except Exception as exc:
            print(f"peaks loop: {exc}", flush=True)


def start() -> None:
    thread = threading.Thread(target=loop, name="sportclip-peaks", daemon=True)
    thread.start()
