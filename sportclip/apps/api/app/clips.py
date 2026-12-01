from __future__ import annotations

import subprocess
import time
import uuid
from pathlib import Path

from app.config import settings
from app.logo import ensure_logo


class ClipError(RuntimeError):
    pass


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        tail = "\n".join(err[-12:])
        raise ClipError(tail or f"ffmpeg exit {proc.returncode}")


def cut_and_watermark(files: list[Path], duration: int) -> tuple[str, Path, dict]:
    if not files:
        raise ClipError("Chưa đủ segment trong khung giờ này.")

    clip_id = uuid.uuid4().hex[:12]
    out_dir = Path(settings.clips_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / f".work-{clip_id}"
    work.mkdir(parents=True, exist_ok=True)
    list_path = work / "concat.txt"
    raw_path = work / "raw.mp4"
    out_name = f"{clip_id}.mp4"
    out_path = out_dir / out_name
    logo = ensure_logo()

    with list_path.open("w", encoding="utf-8") as handle:
        for file_path in files:
            posix = file_path.resolve().as_posix()
            handle.write(f"file '{posix}'\n")

    t0 = time.perf_counter()
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_path),
            "-t",
            str(duration + 2),
            "-c",
            "copy",
            "-bsf:a",
            "aac_adtstoasc",
            "-movflags",
            "+faststart",
            str(raw_path),
        ]
    )
    concat_ms = int((time.perf_counter() - t0) * 1000)

    t1 = time.perf_counter()
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_path),
            "-i",
            str(logo),
            "-filter_complex",
            "[1:v]scale=200:-1[wm];[0:v][wm]overlay=W-w-24:24:format=auto",
            "-t",
            str(duration),
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(out_path),
        ]
    )
    encode_ms = int((time.perf_counter() - t1) * 1000)

    for leftover in work.glob("*"):
        leftover.unlink(missing_ok=True)
    work.rmdir()

    if not out_path.exists() or out_path.stat().st_size < 1000:
        raise ClipError("Không xuất được file clip.")

    return out_name, out_path, {
        "concat_ms": concat_ms,
        "encode_ms": encode_ms,
        "total_ms": concat_ms + encode_ms,
    }
