"""
All data objects used across the pipeline.

Every object has to_dict() / from_dict() for JSON serialisation.
Nothing here has side effects — pure data containers only.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional


CATEGORIES = ["ai", "hacking", "astrology", "other"]

PRIORITY_LEVELS = ["READ", "SKIM", "SKIP", "HOLD", "EXPIRED"]

ENGAGEMENT_STATES = ["none", "done", "re-read", "pinned", "skip", "later"]

CONTENT_TYPES = [
    "article",
    "video",
    "video_no_transcript",
    "paywalled",
    "fetch_failed",
    "unknown",
]

TIER_HOT = "hot"
TIER_WARM = "warm"
TIER_COLD = "cold"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Raw input — written to queue/unprocessed.json
# ---------------------------------------------------------------------------

@dataclass
class LinkObject:
    url: str
    source: str                          # discord | telegram | chrome | manual
    saved_at: str = field(default_factory=_now_iso)
    id: str = field(default_factory=_new_uuid)
    note: Optional[str] = None
    processed: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "LinkObject":
        return cls(
            id=d["id"],
            url=d["url"],
            source=d["source"],
            note=d.get("note"),
            saved_at=d["saved_at"],
            processed=d.get("processed", False),
        )


# ---------------------------------------------------------------------------
# Processed item — written to index/{category}.json
# ---------------------------------------------------------------------------

@dataclass
class IndexItem:
    id: str
    url: str
    source: str
    saved_at: str
    # filled by ingest
    title: str = ""
    gist: str = ""
    primary_category: str = "other"
    secondary_categories: list = field(default_factory=list)
    confidence: dict = field(default_factory=lambda: {c: 0 for c in CATEGORIES})
    priority: str = "READ"
    priority_reason: str = ""
    redundancy_score: int = 0
    content_type: str = "unknown"
    note: Optional[str] = None
    processed_at: Optional[str] = None
    # filled by digest (after posting to Discord)
    discord_message_id: Optional[str] = None
    discord_channel_id: Optional[str] = None
    # filled by reporter
    engagement: str = "none"
    engagement_updated_at: Optional[str] = None
    age_reset_at: Optional[str] = None
    tier: str = TIER_HOT
    is_partial: bool = False            # true when content was unavailable
    # v2 — user-editable fields (written by web UI, never by pipeline)
    user_note: Optional[str] = None     # personal note added via web UI
    highlights: list = field(default_factory=list)  # list of highlighted text strings

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "IndexItem":
        return cls(
            id=d["id"],
            url=d["url"],
            source=d["source"],
            saved_at=d["saved_at"],
            title=d.get("title", ""),
            gist=d.get("gist", ""),
            primary_category=d.get("primary_category", "other"),
            secondary_categories=d.get("secondary_categories", []),
            confidence=d.get("confidence", {c: 0 for c in CATEGORIES}),
            priority=d.get("priority", "READ"),
            priority_reason=d.get("priority_reason", ""),
            redundancy_score=d.get("redundancy_score", 0),
            content_type=d.get("content_type", "unknown"),
            note=d.get("note"),
            processed_at=d.get("processed_at"),
            discord_message_id=d.get("discord_message_id"),
            discord_channel_id=d.get("discord_channel_id"),
            engagement=d.get("engagement", "none"),
            engagement_updated_at=d.get("engagement_updated_at"),
            age_reset_at=d.get("age_reset_at"),
            tier=d.get("tier", TIER_HOT),
            is_partial=d.get("is_partial", False),
            user_note=d.get("user_note"),
            highlights=d.get("highlights", []),
        )


# ---------------------------------------------------------------------------
# Reporter decision log — appended to audit/decisions.log (JSONL)
# ---------------------------------------------------------------------------

@dataclass
class DecisionLogEntry:
    action: str
    reason: str
    triggered_by: str
    timestamp: str = field(default_factory=_now_iso)
    item_id: Optional[str] = None
    confidence: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "DecisionLogEntry":
        return cls(
            timestamp=d["timestamp"],
            item_id=d.get("item_id"),
            action=d["action"],
            reason=d["reason"],
            confidence=d.get("confidence", 0),
            triggered_by=d["triggered_by"],
        )


# ---------------------------------------------------------------------------
# Internal — not persisted
# ---------------------------------------------------------------------------

@dataclass
class FetchResult:
    url: str
    content_type: str           # one of CONTENT_TYPES
    raw_text: str = ""
    title: str = ""
    fetch_error: Optional[str] = None


@dataclass
class LLMAnalysisResult:
    gist: str
    title: str
    category_confidence: dict   # {"ai": 81, "hacking": 34, ...}
    priority: str
    priority_reason: str
    redundancy_score: int       # 0-100
    content_type: str
    is_partial: bool = False
