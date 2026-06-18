"""
Polls a Telegram chat for new messages containing URLs.
Produces LinkObject(source="telegram") entries, appends to queue.

Uses the Bot API in polling mode (no webhook, no persistent process).
Runs once per ingest cron — stateless between runs via telegram_state.json.

Setup:
  1. Create a bot via @BotFather → get TELEGRAM_BOT_TOKEN
  2. Add the bot to your private chat/group
  3. Set TELEGRAM_CHAT_ID to restrict which chat is read
  4. Set both secrets in GitHub Actions
"""

import re
from datetime import datetime, timezone

import requests

from scripts.shared import config, storage
from scripts.shared.schemas import LinkObject

_URL_RE = re.compile(r"https?://[^\s]+")
_API_BASE = "https://api.telegram.org/bot"


def _get_updates(offset: int | None) -> list[dict]:
    params: dict = {"limit": 100, "timeout": 0}
    if offset is not None:
        params["offset"] = offset
    try:
        resp = requests.get(
            f"{_API_BASE}{config.TELEGRAM_BOT_TOKEN}/getUpdates",
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json().get("result", [])
    except Exception as e:
        print(f"[telegram_reader] ERROR fetching updates: {e}")
        return []


def _load_state() -> dict:
    import json, os
    if os.path.exists(config.PATH_TELEGRAM_STATE):
        with open(config.PATH_TELEGRAM_STATE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"last_update_id": None}


def _save_state(state: dict) -> None:
    import json, os, tempfile
    os.makedirs("queue", exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir="queue", suffix=".tmp", delete=False, encoding="utf-8") as tmp:
        json.dump(state, tmp)
        tmp_path = tmp.name
    os.replace(tmp_path, config.PATH_TELEGRAM_STATE)


def poll_telegram() -> list[LinkObject]:
    if not config.TELEGRAM_BOT_TOKEN:
        print("[telegram_reader] TELEGRAM_BOT_TOKEN not set — skipping.")
        return []

    state = _load_state()
    last_id = state.get("last_update_id")
    offset = (last_id + 1) if last_id is not None else None

    updates = _get_updates(offset)
    if not updates:
        print("[telegram_reader] No new Telegram updates.")
        return []

    new_links: list[LinkObject] = []
    latest_update_id = last_id

    for update in updates:
        update_id = update["update_id"]
        latest_update_id = update_id

        message = update.get("message") or update.get("channel_post")
        if not message:
            continue

        # Restrict to configured chat if set
        chat_id = str(message.get("chat", {}).get("id", ""))
        if config.TELEGRAM_CHAT_ID and chat_id != config.TELEGRAM_CHAT_ID:
            continue

        # Skip bot messages
        if message.get("from", {}).get("is_bot", False):
            continue

        text = message.get("text", "") or message.get("caption", "")
        if not text:
            continue

        m = _URL_RE.search(text)
        if not m:
            continue

        url = m.group(0).rstrip(".,;)")
        note = text.replace(url, "").strip() or None

        new_links.append(LinkObject(
            url=url,
            source="telegram",
            note=note,
            saved_at=datetime.now(timezone.utc).isoformat(),
        ))
        print(f"[telegram_reader] Found: {url}")

    if latest_update_id and latest_update_id != last_id:
        _save_state({"last_update_id": latest_update_id})

    print(f"[telegram_reader] {len(new_links)} new link(s) from Telegram.")
    return new_links
