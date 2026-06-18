"""
Promotes items through storage tiers based on age and engagement.

  hot  → warm : age > HOT_MAX_DAYS  AND engagement not pinned
  warm → cold : age > WARM_MAX_DAYS (pinned items are immune)

Returns a summary dict and list of DecisionLogEntry objects.
"""

from datetime import datetime, timezone

from dateutil.parser import isoparse

from scripts.shared import config, storage
from scripts.shared.schemas import (
    CATEGORIES, TIER_HOT, TIER_WARM, TIER_COLD,
    IndexItem, DecisionLogEntry,
)


def promote_tiers() -> tuple[dict, list[DecisionLogEntry]]:
    """
    Run tier promotion for all categories.
    Returns (summary_dict, decisions_list).
    """
    now = datetime.now(timezone.utc)
    decisions: list[DecisionLogEntry] = []
    summary = {"moved_to_warm": 0, "moved_to_cold": 0}

    for cat in CATEGORIES:
        hot_items  = storage.load_index(cat)
        warm_items = storage.load_warm(cat)

        stay_hot:  list[IndexItem] = []
        go_warm:   list[IndexItem] = []

        for item in hot_items:
            if item.engagement == "pinned":
                stay_hot.append(item)
                continue

            age_days = _age_days(item, now)
            if age_days >= config.HOT_MAX_DAYS:
                item.tier = TIER_WARM
                go_warm.append(item)
                decisions.append(DecisionLogEntry(
                    item_id=item.id,
                    action="PROMOTED_TO_WARM",
                    reason=f"Age {age_days}d >= hot threshold {config.HOT_MAX_DAYS}d, engagement={item.engagement}",
                    confidence=95,
                    triggered_by="reporter_cron",
                ))
            else:
                stay_hot.append(item)

        # hot → warm
        if go_warm:
            warm_items.extend(go_warm)
            storage.save_index(cat, stay_hot)
            storage.save_warm(cat, warm_items)
            summary["moved_to_warm"] += len(go_warm)
            print(f"[tier_promoter] {len(go_warm)} item(s) hot→warm in #{cat}")

        # warm → cold
        stay_warm: list[IndexItem] = []
        go_cold:   list[IndexItem] = []

        for item in warm_items:
            if item.engagement == "pinned":
                stay_warm.append(item)
                continue
            age_days = _age_days(item, now)
            if age_days >= config.WARM_MAX_DAYS:
                item.tier = TIER_COLD
                go_cold.append(item)
                decisions.append(DecisionLogEntry(
                    item_id=item.id,
                    action="PROMOTED_TO_COLD",
                    reason=f"Age {age_days}d >= warm threshold {config.WARM_MAX_DAYS}d",
                    confidence=95,
                    triggered_by="reporter_cron",
                ))
            else:
                stay_warm.append(item)

        if go_cold:
            storage.save_warm(cat, stay_warm)
            _archive_cold(go_cold)
            summary["moved_to_cold"] += len(go_cold)
            print(f"[tier_promoter] {len(go_cold)} item(s) warm→cold in #{cat}")

    return summary, decisions


def _age_days(item: IndexItem, now: datetime) -> int:
    reference_str = item.age_reset_at or item.saved_at
    try:
        reference = isoparse(reference_str)
        return (now - reference).days
    except Exception:
        return 0


def _archive_cold(items: list[IndexItem]) -> None:
    """Group items by saved_at month and append to cold archive blobs."""
    by_month: dict[str, list[IndexItem]] = {}
    for item in items:
        try:
            month = isoparse(item.saved_at).strftime("%Y-%m")
        except Exception:
            month = "unknown"
        by_month.setdefault(month, []).append(item)

    for month, month_items in by_month.items():
        storage.append_cold(month, month_items)
        print(f"[tier_promoter] Archived {len(month_items)} item(s) to cold/{month}.json")
