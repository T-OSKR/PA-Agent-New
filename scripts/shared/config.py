"""
Single source of truth for all environment variables, constants, and channel mappings.
Fails loudly at import time if a required secret is missing — no silent misconfiguration.

v2 additions: Telegram, Reddit, YouTube API keys (all optional — only required when
the corresponding poller is enabled in its config YAML).
"""

import os
import sys

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _require(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        print(f"[config] ERROR: required env var '{name}' is not set.", file=sys.stderr)
        sys.exit(1)
    return val


def _optional(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


# ---------------------------------------------------------------------------
# Discord
# ---------------------------------------------------------------------------

DISCORD_BOT_TOKEN: str = _require("DISCORD_BOT_TOKEN")

DISCORD_API_BASE = "https://discord.com/api/v10"

# Channel IDs — set as GitHub Actions secrets
CHANNEL_INBOX:     str = _require("DISCORD_INBOX_CHANNEL_ID")
CHANNEL_AI:        str = _require("DISCORD_AI_CHANNEL_ID")
CHANNEL_HACKING:   str = _require("DISCORD_HACKING_CHANNEL_ID")
CHANNEL_ASTROLOGY: str = _require("DISCORD_ASTROLOGY_CHANNEL_ID")
CHANNEL_OTHER:     str = _require("DISCORD_OTHER_CHANNEL_ID")
CHANNEL_DIGEST:    str = _require("DISCORD_DIGEST_CHANNEL_ID")
CHANNEL_REPORTER:  str = _require("DISCORD_REPORTER_CHANNEL_ID")
CHANNEL_FAILED:    str = _require("DISCORD_FAILED_CHANNEL_ID")

# Maps category name → channel ID (used by digest poster)
CATEGORY_CHANNELS: dict = {
    "ai":        CHANNEL_AI,
    "hacking":   CHANNEL_HACKING,
    "astrology": CHANNEL_ASTROLOGY,
    "other":     CHANNEL_OTHER,
}

# ---------------------------------------------------------------------------
# LLM (stub-safe — not required until real LLM is wired in)
# ---------------------------------------------------------------------------

LLM_API_KEY:      str = _optional("LLM_API_KEY")
LLM_API_BASE_URL: str = _optional("LLM_API_BASE_URL")
LLM_MODEL:        str = _optional("LLM_MODEL", "gpt-4o")

# ---------------------------------------------------------------------------
# GitHub (provided automatically by Actions; also used locally via PAT)
# ---------------------------------------------------------------------------

GITHUB_TOKEN: str = _require("GITHUB_TOKEN")
GITHUB_REPO:  str = _require("GITHUB_REPOSITORY")   # "owner/repo"

# ---------------------------------------------------------------------------
# v2 — Telegram (optional — only required when telegram_reader is enabled)
# ---------------------------------------------------------------------------

TELEGRAM_BOT_TOKEN: str = _optional("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID:   str = _optional("TELEGRAM_CHAT_ID")   # restrict to one chat

# ---------------------------------------------------------------------------
# v2 — Reddit (optional — only required when reddit_poller is enabled)
# ---------------------------------------------------------------------------

REDDIT_CLIENT_ID:     str = _optional("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET: str = _optional("REDDIT_CLIENT_SECRET")
REDDIT_USERNAME:      str = _optional("REDDIT_USERNAME")
REDDIT_PASSWORD:      str = _optional("REDDIT_PASSWORD")
REDDIT_USER_AGENT:    str = _optional("REDDIT_USER_AGENT", "PA-Agent/2.0")

# ---------------------------------------------------------------------------
# v2 — YouTube Data API (optional — only required when youtube_monitor is enabled)
# ---------------------------------------------------------------------------

YOUTUBE_API_KEY: str = _optional("YOUTUBE_API_KEY")

# ---------------------------------------------------------------------------
# Tier age thresholds (days)
# ---------------------------------------------------------------------------

HOT_MAX_DAYS  = 60
WARM_MAX_DAYS = 180

# Items with no engagement older than this are flagged stale
STALE_DAYS = 30

# Snooze duration for 🤔 Later reaction
SNOOZE_DAYS = 7

# ---------------------------------------------------------------------------
# Tagging confidence thresholds (%)
# ---------------------------------------------------------------------------

PRIMARY_THRESHOLD   = 60   # ≥ this → primary category
SECONDARY_THRESHOLD = 30   # ≥ this → secondary tag

# ---------------------------------------------------------------------------
# Redundancy
# ---------------------------------------------------------------------------

REDUNDANCY_HOLD_THRESHOLD    = 70
LLM_REDUNDANCY_CONTEXT_LIMIT = 50

# ---------------------------------------------------------------------------
# Reporter prefs update cycle (days)
# ---------------------------------------------------------------------------

PREFS_UPDATE_DAYS = 30
PREFS_MIN_SIGNAL  = 3

# ---------------------------------------------------------------------------
# Reaction emoji → engagement state mapping
# ---------------------------------------------------------------------------

REACTION_MAP: dict = {
    "✅": "done",
    "🔁": "re-read",
    "⭐": "pinned",
    "❌": "skip",
    "🤔": "later",
}

POST_REACTIONS = ["✅", "🔁", "⭐", "❌", "🤔"]

# ---------------------------------------------------------------------------
# File paths (relative to repo root — workflows run from repo root)
# ---------------------------------------------------------------------------

PATH_QUEUE_UNPROCESSED  = "queue/unprocessed.json"
PATH_QUEUE_STATE        = "queue/state.json"
PATH_TELEGRAM_STATE     = "queue/telegram_state.json"
PATH_REDDIT_STATE       = "queue/reddit_state.json"
PATH_YOUTUBE_STATE      = "queue/youtube_state.json"
PATH_AUDIT_LOG          = "audit/decisions.log"
PATH_USER_PREFS         = "audit/user_prefs.yaml"
PATH_REDDIT_CONFIG      = "audit/reddit_config.yaml"
PATH_YOUTUBE_CONFIG     = "audit/youtube_subscriptions.yaml"


def index_path(category: str) -> str:
    return f"index/{category}.json"

def warm_path(category: str) -> str:
    return f"archive/warm/{category}.json"

def cold_path(year_month: str) -> str:
    return f"archive/cold/{year_month}.json"
