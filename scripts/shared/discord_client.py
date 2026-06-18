"""
Thin wrapper around the Discord REST API v10.

Uses requests (not discord.py) because these are cron scripts, not
persistent event-loop bots. All methods handle rate limiting via the
Retry-After header and raise typed exceptions for auth vs network errors.
"""

import time
import urllib.parse
from typing import Optional

import requests

from scripts.shared.config import DISCORD_BOT_TOKEN, DISCORD_API_BASE


class DiscordAuthError(Exception):
    pass


class DiscordAPIError(Exception):
    pass


def _headers() -> dict:
    return {
        "Authorization": f"Bot {DISCORD_BOT_TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "PA-Agent/1.0",
    }


def _request(method: str, path: str, **kwargs) -> dict | list | None:
    url = f"{DISCORD_API_BASE}{path}"
    for attempt in range(5):
        resp = requests.request(method, url, headers=_headers(), timeout=30, **kwargs)

        if resp.status_code == 429:
            retry_after = float(resp.json().get("retry_after", 1))
            time.sleep(retry_after + 0.1)
            continue

        if resp.status_code == 401:
            raise DiscordAuthError("Invalid bot token — check DISCORD_BOT_TOKEN secret.")

        if resp.status_code == 403:
            raise DiscordAuthError(
                f"Bot lacks permission for {path}. "
                "Ensure MESSAGE_CONTENT intent is enabled and bot has Read/Send permissions."
            )

        if resp.status_code == 204:
            return None  # no content (e.g. add_reaction success)

        if not resp.ok:
            raise DiscordAPIError(
                f"Discord API error {resp.status_code} on {method} {path}: {resp.text[:200]}"
            )

        return resp.json()

    raise DiscordAPIError(f"Rate limit not resolved after 5 retries on {path}")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_messages(channel_id: str, after: Optional[str] = None, limit: int = 100) -> list[dict]:
    """Return up to `limit` messages from a channel, optionally after a message ID."""
    params = {"limit": min(limit, 100)}
    if after:
        params["after"] = after
    result = _request("GET", f"/channels/{channel_id}/messages", params=params)
    return result if isinstance(result, list) else []


def post_message(channel_id: str, content: str) -> str:
    """Post a message and return its ID."""
    result = _request("POST", f"/channels/{channel_id}/messages", json={"content": content})
    return result["id"]


def add_reaction(channel_id: str, message_id: str, emoji: str) -> None:
    """Add a reaction to a message. Emoji can be a unicode char or 'name:id'."""
    encoded = urllib.parse.quote(emoji)
    _request("PUT", f"/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me")


def get_reactions(channel_id: str, message_id: str, emoji: str) -> list[str]:
    """Return list of user IDs who reacted with emoji on a message."""
    encoded = urllib.parse.quote(emoji)
    result = _request(
        "GET",
        f"/channels/{channel_id}/messages/{message_id}/reactions/{encoded}",
        params={"limit": 100},
    )
    if not isinstance(result, list):
        return []
    # Filter out the bot's own reaction (bots add reactions as UI affordance)
    return [u["id"] for u in result if not u.get("bot", False)]
