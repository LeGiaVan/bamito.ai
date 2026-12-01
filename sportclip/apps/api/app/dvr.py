from __future__ import annotations

from app.buffer import list_segments


def m3u8_for_court(court_id: str, public_prefix: str) -> str:
    segs = list_segments(court_id)
    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
        "#EXT-X-TARGETDURATION:3",
        "#EXT-X-PLAYLIST-TYPE:EVENT",
    ]
    if not segs:
        lines += ["#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-ENDLIST"]
        return "\n".join(lines) + "\n"
    seq = 0
    try:
        seq = int(float(segs[0].path.stem.split("-", 1)[0]))
    except ValueError:
        seq = 0
    lines.append(f"#EXT-X-MEDIA-SEQUENCE:{seq}")
    for seg in segs:
        dur = max(0.5, seg.end - seg.start)
        lines.append(f"#EXTINF:{dur:.3f},")
        lines.append(f"{public_prefix}/{seg.path.name}")
    lines.append("#EXT-X-ENDLIST")
    return "\n".join(lines) + "\n"
