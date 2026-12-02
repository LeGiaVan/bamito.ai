from __future__ import annotations

import asyncio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.db import court_by_token, find_court

router = APIRouter(prefix="/api/v1/ingest", tags=["ingest"])
_procs: dict[str, asyncio.subprocess.Process] = {}
_lock = asyncio.Lock()


def _token(request: Request, token: str) -> str:
    raw = (token or "").strip()
    if raw:
        return raw
    auth = request.headers.get("authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth.split(" ", 1)[1].strip()
    return (request.headers.get("x-stream-token") or "").strip()


async def _stop(court_id: str) -> None:
    proc = _procs.pop(court_id, None)
    if proc is None or proc.returncode is not None:
        return
    try:
        if proc.stdin:
            proc.stdin.close()
        proc.kill()
        await asyncio.wait_for(proc.wait(), timeout=5)
    except Exception:
        pass


@router.api_route("/{court_id}", methods=["PUT", "POST"])
async def ingest(court_id: str, request: Request, token: str = ""):
    court = find_court(court_id)
    if not court:
        raise HTTPException(status_code=404, detail="Không tìm thấy sân.")
    supplied = _token(request, token)
    by_token = court_by_token(supplied)
    if not supplied or court.get("stream_token") != supplied:
        if not by_token or by_token.get("court_id") != court_id:
            raise HTTPException(status_code=401, detail="Sai stream_token.")
    dest = (
        f"srt://127.0.0.1:8890?streamid=publish:{court_id}:publisher:"
        f"{court['stream_token']}&pkt_size=1316"
    )
    async with _lock:
        await _stop(court_id)
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "warning",
            "-fflags",
            "+genpts+igndts",
            "-i",
            "pipe:0",
            "-c",
            "copy",
            "-f",
            "mpegts",
            dest,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _procs[court_id] = proc
    bytes_in = 0
    try:
        async for chunk in request.stream():
            if not chunk:
                continue
            if proc.stdin is None:
                break
            proc.stdin.write(chunk)
            await proc.stdin.drain()
            bytes_in += len(chunk)
        if proc.stdin:
            proc.stdin.close()
        await proc.wait()
    except Exception as exc:
        await _stop(court_id)
        raise HTTPException(status_code=400, detail=f"Mất luồng ingest: {exc}") from exc
    finally:
        async with _lock:
            if _procs.get(court_id) is proc:
                _procs.pop(court_id, None)
    if bytes_in < 200:
        err = ""
        if proc.stderr:
            err = (await proc.stderr.read())[-400:].decode("utf-8", errors="ignore")
        raise HTTPException(status_code=400, detail=err or "Không nhận được video.")
    return JSONResponse({"ok": True, "court_id": court_id, "bytes": bytes_in})
