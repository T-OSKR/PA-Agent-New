"""
Analyzes 30 days of reaction data and updates audit/user_prefs.yaml
with learned patterns. Runs once every PREFS_UPDATE_DAYS days.

Merge strategy:
  - Manually added entries are preserved (never overwritten).
  - Learned entries are tagged with _learned_at in the YAML.
  - Patterns below PREFS_MIN_SIGNAL threshold are removed from learned lists.
"""

from datetime import datetime, timezone
from urllib.parse import urlparse

from dateutil.parser import isoparse

from scripts.shared import config, storage
from scripts.shared.schemas import DecisionLogEntry, CATEGORIES


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lstrip("www.")
    except Exception:
        return ""


def _should_run(state: dict) -> bool:
    last = state.get("last_prefs_update")
    if not last:
        return True
    try:
        days_since = (datetime.now(timezone.utc) - isoparse(last)).days
        return days_since >= config.PREFS_UPDATE_DAYS
    except Exception:
        return True


def maybe_update_prefs() -> str | None:
    """
    Run the prefs update if the 30-day cycle is due.
    Returns a human-readable summary string, or None if skipped.
    """
    state = storage.load_state()
    if not _should_run(state):
        print("[prefs_updater] Prefs update not due yet — skipping.")
        return None

    print("[prefs_updater] Running 30-day prefs update.")
    prefs = storage.load_user_prefs()
    all_items = storage.load_all_hot()

    # Also include warm items for signal
    for cat in CATEGORIES:
        all_items.extend(storage.load_warm(cat))

    # Only items with actual engagement signal
    engaged = [i for i in all_items if i.engagement not in ("none", "later")]

    # ── Source reputation ─────────────────────────────────────────────────────
    source_stats: dict[str, dict] = {}
    for item in all_items:
        d = _domain(item.url)
        if not d:
            continue
        stats = source_stats.setdefault(d, {"total": 0, "positive": 0, "negative": 0})
        stats["total"] += 1
        if item.engagement in ("pinned", "re-read", "done"):
            stats["positive"] += 1
        elif item.engagement == "skip":
            stats["negative"] += 1

    new_high_value = []
    new_low_value  = []
    for domain, stats in source_stats.items():
        if stats["total"] < config.PREFS_MIN_SIGNAL:
            continue
        ratio = stats["positive"] / stats["total"]
        neg_ratio = stats["negative"] / stats["total"]
        if ratio >= 0.6:
            new_high_value.append(domain)
        elif neg_ratio >= 0.6:
            new_low_value.append(domain)

    # ── Skip pattern detection ────────────────────────────────────────────────
    skip_items = [i for i in engaged if i.engagement == "skip"]
    skip_content_types: dict[str, int] = {}
    for item in skip_items:
        ct = item.content_type
        skip_content_types[ct] = skip_content_types.get(ct, 0) + 1

    new_skip_patterns = [
        ct for ct, count in skip_content_types.items()
        if count >= config.PREFS_MIN_SIGNAL
    ]

    # ── Merge into prefs ──────────────────────────────────────────────────────
    user_prefs = prefs.get("user_preferences", {})
    meta = prefs.get("_meta", {})

    # Preserve manually added entries by tracking what was previously learned
    prev_learned_high  = set(meta.get("learned_high_value_sources", []))
    prev_learned_low   = set(meta.get("learned_low_value_sources", []))
    prev_learned_skip  = set(meta.get("learned_skip_patterns", []))

    existing_high = set(user_prefs.get("high_value_sources", []))
    existing_low  = set(user_prefs.get("low_value_sources", []))
    existing_skip = set(user_prefs.get("tends_to_skip", []))

    # Manual entries = existing - previously learned
    manual_high = existing_high - prev_learned_high
    manual_low  = existing_low  - prev_learned_low
    manual_skip = existing_skip - prev_learned_skip

    # New learned sets
    learned_high = set(new_high_value)
    learned_low  = set(new_low_value)
    learned_skip = set(new_skip_patterns)

    user_prefs["high_value_sources"] = sorted(manual_high | learned_high)
    user_prefs["low_value_sources"]  = sorted(manual_low  | learned_low)
    user_prefs["tends_to_skip"]      = sorted(manual_skip | learned_skip)

    now_iso = datetime.now(timezone.utc).isoformat()
    prefs["user_preferences"] = user_prefs
    prefs["_meta"] = {
        "last_updated": now_iso,
        "learned_high_value_sources": sorted(learned_high),
        "learned_low_value_sources":  sorted(learned_low),
        "learned_skip_patterns":      sorted(learned_skip),
    }

    storage.save_user_prefs(prefs)

    # Update state
    state["last_prefs_update"] = now_iso
    storage.save_state(state)

    summary = (
        f"Prefs updated: {len(learned_skip)} skip pattern(s) · "
        f"{len(learned_high)} high-value source(s) · "
        f"{len(learned_low)} low-value source(s) · "
        f"next update in {config.PREFS_UPDATE_DAYS} days"
    )
    print(f"[prefs_updater] {summary}")
    return summary
