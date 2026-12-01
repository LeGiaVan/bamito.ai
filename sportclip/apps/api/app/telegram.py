from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from app.config import settings


def send_alert(text: str) -> dict:
    token = settings.telegram_bot_token.strip()
    chat = settings.telegram_chat_id.strip()
    if not token or not chat:
        return {"sent": False, "reason": "telegram_not_configured"}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode(
        {"chat_id": chat, "text": text, "disable_web_page_preview": "true"}
    ).encode()
    req = urllib.request.Request(url, data=payload, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return {"sent": bool(body.get("ok")), "telegram": body}
    except urllib.error.URLError as exc:
        return {"sent": False, "reason": str(exc)}
