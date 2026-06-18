"""
Builds all formatted message strings for a digest cycle.

Reads the hot index, separates new items (processed this cycle) from
existing ones, and returns a DigestPayload with everything ready to post.
No Discord calls here — pure formatting.
"""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlparse

from scripts.shared import storage
from scripts.shared.schemas import CATEGORIES, IndexItem

# Priority display config
_PRIORITY_ICON = {
    "READ":    "✅ READ",
    "SKIM":    "👀 SKIM",
    "SKIP":    "⏭ SKIP",
    "HOLD":    "⏸ HOLD",
    "EXPIRED": "🗓 EXPIRED",
}

_CATEGORY_ICON = {
    "ai":        "📁 AI",
    "hacking":   "💻 HACKING",
    "astrology": "🔮 ASTROLOGY",
    "other":     "📦 OTHER",
}


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lstrip("www.")
    except Exception:
        return url


def _is_new_this_cycle(item: IndexItem, since_iso: str | None) -> bool:
    if not since_iso or not item.processed_at:
        return False
    return item.processed_at >= since_iso


@dataclass
class DigestPayload:
    # Per-category channel posts: {category: [(item, message_text), ...]}
    category_posts: dict = field(default_factory=dict)
    # Full rollup for #digest
    digest_text: str = ""
    # Reporter summary for #reporter
    reporter_text: str = ""
    # Failure messages for #failed
    failed_texts: list = field(default_factory=list)


def _format_category_post(item: IndexItem) -> str:
    """Format a single item for posting to its category channel."""
    icon = _PRIORITY_ICON.get(item.priority, item.priority)
    tags = ""
    if item.secondary_categories:
        tags = "  `[" + " · ".join(item.secondary_categories) + "]`"
    note = f"\n> {item.note}" if item.note else ""
    partial_warn = "\n⚠️ *Content unavailable — summary based on title only.*" if item.is_partial else ""

    return (
        f"**{icon}** — {item.title or item.url}\n"
        f"{item.gist}\n"
        f"`{_domain(item.url)}`{tags}{note}{partial_warn}\n"
        f"🔗 {item.url}"
    )


def _format_digest_line(item: IndexItem) -> str:
    icon = _PRIORITY_ICON.get(item.priority, item.priority)
    tags = ""
    if item.secondary_categories:
        tags = f"  `[{' · '.join(item.secondary_categories)}]`"
    reason = f" — {item.priority_reason}" if item.priority_reason else ""
    return f"  {icon}   — \"{item.title or item.url}\"{reason}\n              `{_domain(item.url)}`{tags}"


def build(reporter_summary: dict | None = None) -> DigestPayload:
    now_iso = datetime.now(timezone.utc).isoformat()

    # Load last digest timestamp to identify new items
    state = storage.load_state()
    last_digest_at = state.get("last_digest_at")

    # Load failed items from ingest summary
    failed_items = []
    ingest_summary_path = "queue/ingest_summary.json"
    if os.path.exists(ingest_summary_path):
        with open(ingest_summary_path, "r", encoding="utf-8") as f:
            ingest_summary = json.load(f)
        failed_items = ingest_summary.get("failed_items", [])

    payload = DigestPayload()

    # ── Per-category posts and digest rollup ─────────────────────────────────
    digest_lines = [f"🧠 **DIGEST** — {datetime.now(timezone.utc).strftime('%b %d, %Y · %H:%M')} UTC\n"]

    for cat in CATEGORIES:
        items = storage.load_index(cat)
        new_items = [i for i in items if _is_new_this_cycle(i, last_digest_at)]
        total_hot = len(items)

        cat_icon = _CATEGORY_ICON.get(cat, cat.upper())
        digest_lines.append(f"\n{cat_icon}  ({len(new_items)} new · {total_hot} in queue)")

        if new_items:
            payload.category_posts[cat] = [
                (item, _format_category_post(item)) for item in new_items
            ]
            for item in new_items:
                digest_lines.append(_format_digest_line(item))
        else:
            digest_lines.append("  *No new items this cycle.*")

    # ── Reporter footer ───────────────────────────────────────────────────────
    if reporter_summary:
        moved_warm = reporter_summary.get("moved_to_warm", 0)
        moved_cold = reporter_summary.get("moved_to_cold", 0)
        clusters   = reporter_summary.get("redundancy_clusters", 0)
        stale      = reporter_summary.get("stale_flagged", 0)
        parts = []
        if moved_warm: parts.append(f"{moved_warm} item(s) moved to warm")
        if moved_cold: parts.append(f"{moved_cold} item(s) moved to cold")
        if clusters:   parts.append(f"{clusters} redundancy cluster(s) flagged")
        if stale:      parts.append(f"{stale} stale item(s) flagged")
        footer = " · ".join(parts) if parts else "No changes this cycle."
        digest_lines.append(f"\n{'─' * 33}\n🗂 Reporter: {footer}\n   See #reporter for details")

    payload.digest_text = "\n".join(digest_lines)

    # ── Reporter channel post ─────────────────────────────────────────────────
    if reporter_summary:
        lines = ["📋 **Reporter cycle summary**\n"]
        for k, v in reporter_summary.items():
            if k != "decisions" and v:
                lines.append(f"• {k.replace('_', ' ').title()}: {v}")
        decisions = reporter_summary.get("decisions", [])
        if decisions:
            lines.append(f"\n**Decisions ({len(decisions)}):**")
            for d in decisions[:10]:   # cap at 10 to avoid Discord 2000-char limit
                lines.append(f"  `{d.get('action','?')}` — {d.get('reason','')[:80]}")
            if len(decisions) > 10:
                lines.append(f"  … and {len(decisions) - 10} more (see audit/decisions.log)")
        payload.reporter_text = "\n".join(lines)
    else:
        payload.reporter_text = "📋 **Reporter** — No reporter data this cycle."

    # ── Failed items ──────────────────────────────────────────────────────────
    for f in failed_items:
        ct = f.get("content_type", "fetch_failed")
        url = f.get("url", "")
        err = f.get("error", "")
        title = f.get("title", "")

        if ct == "video_no_transcript":
            msg = (
                f"⚠️ **NO TRANSCRIPT** — {url}\n"
                f"   Reason: No captions/transcript available\n"
                f"   Action: Saved title only, no gist generated\n"
                f"   → React ✅ to archive · 🔁 to retry later"
            )
        elif ct == "paywalled":
            msg = (
                f"❌ **FAILED** — {url}\n"
                f"   Reason: Paywall detected — could not extract content\n"
                f"   Action: Saved to index, marked content_type: paywalled\n"
                f"   → React ✅ to archive · ⭐ to keep as reminder"
            )
        else:
            msg = (
                f"❌ **FAILED** — {url}\n"
                f"   Reason: {err[:120] if err else 'Unknown fetch error'}\n"
                f"   Action: Saved to index, marked content_type: fetch_failed\n"
                f"   → React ✅ to archive"
            )
        payload.failed_texts.append(msg)

    # Update last_digest_at
    state["last_digest_at"] = now_iso
    storage.save_state(state)

    return payload
