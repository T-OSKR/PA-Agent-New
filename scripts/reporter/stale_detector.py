"""
Flags hot-tier items that have gone stale (no engagement, older than STALE_DAYS).
Returns DecisionLogEntry objects — does not mutate the index directly.
"""

from datetime import datetime, timezone

from dateutil.relativedelta import relativedelta
from dateutil.parser import isoparse

from scripts.shared import config
from scripts.shared.schemas import IndexItem, DecisionLogEntry, CATEGORIES
from scripts.shared import storage


def detect_stale() -> list[DecisionLogEntry]:
    """
    Scan all hot-tier items. Flag any with engagement=='none' and
    effective age > STALE_DAYS as STALE_FLAGGED.
    """
    now = datetime.now(timezone.utc)
    decisions = []

    for cat in CATEGORIES:
        items = storage.load_index(cat)
        for item in items:
            if item.engagement != "none":
                continue
            if item.tier != "hot":
                continue

            # Use age_reset_at if set (🔁 reaction resets the clock)
            reference_date_str = item.age_reset_at or item.saved_at
            try:
                reference_date = isoparse(reference_date_str)
            except Exception:
                continue

            age_days = (now - reference_date).days
            if age_days >= config.STALE_DAYS:
                decisions.append(DecisionLogEntry(
                    item_id=item.id,
                    action="STALE_FLAGGED",
                    reason=f"No engagement after {age_days} days (threshold: {config.STALE_DAYS})",
                    confidence=90,
                    triggered_by="reporter_cron",
                ))

    print(f"[stale_detector] {len(decisions)} stale item(s) flagged.")
    return decisions


def detect_redundancy() -> list[DecisionLogEntry]:
    """
    Within each category, find clusters of items with high redundancy_score.
    Flag the lowest-priority ones as HOLD.

    Items are considered a cluster when redundancy_score >= REDUNDANCY_HOLD_THRESHOLD.
    Within a cluster, the highest-priority item is kept; the rest are flagged HOLD.
    """
    decisions = []
    priority_rank = {"READ": 0, "SKIM": 1, "HOLD": 2, "SKIP": 3, "EXPIRED": 4}

    for cat in CATEGORIES:
        items = storage.load_index(cat)
        high_redundancy = [
            i for i in items
            if i.redundancy_score >= config.REDUNDANCY_HOLD_THRESHOLD
            and i.tier == "hot"
            and i.engagement not in ("pinned", "done")
        ]

        if len(high_redundancy) < 2:
            continue

        # Sort by priority (best first), then by saved_at (newest first)
        high_redundancy.sort(key=lambda i: (
            priority_rank.get(i.priority, 99),
            i.saved_at,
        ))

        # Keep the best item, flag the rest
        for item in high_redundancy[1:]:
            decisions.append(DecisionLogEntry(
                item_id=item.id,
                action="HOLD",
                reason=(
                    f"Redundant with {len(high_redundancy) - 1} other unread {cat} item(s) "
                    f"(redundancy_score={item.redundancy_score})"
                ),
                confidence=item.redundancy_score,
                triggered_by="reporter_cron",
            ))

    print(f"[stale_detector] {len(decisions)} redundancy HOLD decision(s).")
    return decisions
