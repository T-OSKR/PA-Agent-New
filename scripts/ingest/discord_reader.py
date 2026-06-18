"""
Polls Discord #inbox for new messages since the last run.
Extracts URLs + optional notes, writes LinkObjects to queue/unprocessed.json.
Updates state.json with the latest message ID so the next run picks up from there.
"""

import re
import sys
from datetime import datetime, timezone

from scripts.shared import config, storage
from scripts.shared import discord_client as dc
from scripts.shared.schemas import LinkObject

# Matches the first URL in a string
_URL_RE = re.compile(r"https?://[^\s]+")


def _extract_url_and_note(text: str) -> tuple[str, str | None]:
    """Return (url, note) from a raw message string. Note is everything except the URL."""
    m = _URL_RE.search(text)
    if not m:
        return "", None
    url = m.group(0).rstrip(".,;)")   # strip trailing punctuation
    note = text.replace(url, "").strip() or None
    return url, note


def poll_inbox() -> list[LinkObject]:
    """
    Fetch new messages from #inbox since last run.
    Returns list of new LinkObjects (not yet written to queue — caller does that).
    """
    state = storage.load_state()
    last_id = state.get("last_inbox_message_id")

    messages = dc.get_messages(config.CHANNEL_INBOX, after=last_id, limit=100)
    if not messages:
        print("[discord_reader] No new messages in #inbox.")
        return []

    # Discord returns messages oldest-first when using after=
    new_links: list[LinkObject] = []
    latest_id = last_id

    for msg in messages:
        msg_id = msg["id"]
        author = msg.get("author", {})
        # Skip bot messages to avoid processing our own digest posts
        if author.get("bot", False):
            latest_id = msg_id
            continue

        content = msg.get("content", "").strip()
        if not content:
            latest_id = msg_id
            continue

        url, note = _extract_url_and_note(content)
        if not url:
            print(f"[discord_reader] Skipping message {msg_id} — no URL found.")
            latest_id = msg_id
            continue

        link = LinkObject(
            url=url,
            source="discord",
            note=note,
            saved_at=datetime.now(timezone.utc).isoformat(),
        )
        new_links.append(link)
        latest_id = msg_id
        print(f"[discord_reader] Found: {url}")

    # Persist the latest message ID so next run starts from here
    if latest_id and latest_id != last_id:
        state["last_inbox_message_id"] = latest_id
        storage.save_state(state)

    print(f"[discord_reader] {len(new_links)} new link(s) found.")
    return new_links


def append_to_queue(new_links: list[LinkObject]) -> None:
    """Merge new links into queue/unprocessed.json (deduplicates by URL)."""
    if not new_links:
        return
    existing = storage.load_queue()
    existing_urls = {item.url for item in existing}
    added = 0
    for link in new_links:
        if link.url not in existing_urls:
            existing.append(link)
            existing_urls.add(link.url)
            added += 1
    storage.save_queue(existing)
    print(f"[discord_reader] {added} link(s) added to queue.")
