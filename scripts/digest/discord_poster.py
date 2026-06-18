"""
Posts digest payload to Discord channels.

Handles:
  - New items → category channels (with reaction buttons)
  - Rollup → #digest
  - Reporter summary → #reporter
  - Failures → #failed

Stores discord_message_id back into each IndexItem so the reporter
can poll reactions later.
"""

import time

from scripts.shared import config, storage
from scripts.shared import discord_client as dc
from scripts.shared.schemas import IndexItem
from scripts.digest.digest_builder import DigestPayload

# Discord message character limit
_MAX_CHARS = 1990


def _chunk(text: str) -> list[str]:
    """Split text into Discord-safe chunks."""
    if len(text) <= _MAX_CHARS:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:_MAX_CHARS])
        text = text[_MAX_CHARS:]
    return chunks


def _post_with_reactions(channel_id: str, content: str) -> str:
    """Post a message and add all 5 reaction buttons. Returns message ID."""
    msg_id = dc.post_message(channel_id, content)
    for emoji in config.POST_REACTIONS:
        try:
            dc.add_reaction(channel_id, msg_id, emoji)
            time.sleep(0.3)   # avoid hitting reaction rate limit (1/0.25s per emoji)
        except Exception as e:
            print(f"[discord_poster] Warning: could not add reaction {emoji}: {e}")
    return msg_id


def post(payload: DigestPayload) -> dict[str, list[IndexItem]]:
    """
    Post everything in the payload to Discord.

    Returns a dict of {category: [updated IndexItems]} with discord_message_id filled in.
    """
    updated: dict[str, list[IndexItem]] = {}

    # ── Category channel posts ────────────────────────────────────────────────
    for cat, posts in payload.category_posts.items():
        channel_id = config.CATEGORY_CHANNELS.get(cat)
        if not channel_id:
            print(f"[discord_poster] No channel ID for category '{cat}' — skipping.")
            continue

        updated[cat] = []
        for item, text in posts:
            try:
                msg_id = _post_with_reactions(channel_id, text[:_MAX_CHARS])
                item.discord_message_id = msg_id
                item.discord_channel_id = channel_id
                updated[cat].append(item)
                print(f"[discord_poster] Posted '{item.title}' to #{cat} (msg {msg_id})")
            except Exception as e:
                print(f"[discord_poster] ERROR posting to #{cat}: {e}")

    # ── Digest rollup ─────────────────────────────────────────────────────────
    if payload.digest_text:
        for chunk in _chunk(payload.digest_text):
            try:
                dc.post_message(config.CHANNEL_DIGEST, chunk)
            except Exception as e:
                print(f"[discord_poster] ERROR posting to #digest: {e}")

    # ── Reporter summary ──────────────────────────────────────────────────────
    if payload.reporter_text:
        for chunk in _chunk(payload.reporter_text):
            try:
                dc.post_message(config.CHANNEL_REPORTER, chunk)
            except Exception as e:
                print(f"[discord_poster] ERROR posting to #reporter: {e}")

    # ── Failures ──────────────────────────────────────────────────────────────
    for msg in payload.failed_texts:
        try:
            dc.post_message(config.CHANNEL_FAILED, msg[:_MAX_CHARS])
        except Exception as e:
            print(f"[discord_poster] ERROR posting to #failed: {e}")

    return updated


def persist_message_ids(updated: dict[str, list[IndexItem]]) -> None:
    """Write discord_message_id back into the hot index files."""
    for cat, items in updated.items():
        if not items:
            continue
        index = storage.load_index(cat)
        id_map = {i.id: i for i in items}
        for idx_item in index:
            if idx_item.id in id_map:
                updated_item = id_map[idx_item.id]
                idx_item.discord_message_id = updated_item.discord_message_id
                idx_item.discord_channel_id = updated_item.discord_channel_id
        storage.save_index(cat, index)
        print(f"[discord_poster] Persisted {len(items)} message ID(s) for #{cat}.")
