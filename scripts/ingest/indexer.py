"""
Writes a processed IndexItem into the correct index/{category}.json file.
Also marks the source LinkObject as processed in queue/unprocessed.json.
"""

from datetime import datetime, timezone

from scripts.shared import config, storage
from scripts.shared.schemas import (
    CATEGORIES,
    PRIMARY_THRESHOLD,
    IndexItem,
    LinkObject,
    LLMAnalysisResult,
    FetchResult,
)

# Re-export thresholds from config (schemas doesn't import config)
_PRIMARY_THRESHOLD   = config.PRIMARY_THRESHOLD
_SECONDARY_THRESHOLD = config.SECONDARY_THRESHOLD


def _pick_primary(confidence: dict) -> str:
    """Return the category with highest confidence, defaulting to 'other'."""
    if not confidence:
        return "other"
    best = max(confidence, key=lambda k: confidence[k])
    return best if confidence[best] >= _PRIMARY_THRESHOLD else "other"


def _pick_secondary(confidence: dict, primary: str) -> list[str]:
    return [
        cat for cat, score in confidence.items()
        if cat != primary and score >= _SECONDARY_THRESHOLD
    ]


def build_index_item(
    link: LinkObject,
    fetch_result: FetchResult,
    analysis: LLMAnalysisResult,
) -> IndexItem:
    primary = _pick_primary(analysis.category_confidence)
    secondary = _pick_secondary(analysis.category_confidence, primary)

    return IndexItem(
        id=link.id,
        url=link.url,
        source=link.source,
        note=link.note,
        saved_at=link.saved_at,
        processed_at=datetime.now(timezone.utc).isoformat(),
        title=analysis.title,
        gist=analysis.gist,
        primary_category=primary,
        secondary_categories=secondary,
        confidence=analysis.category_confidence,
        priority=analysis.priority,
        priority_reason=analysis.priority_reason,
        redundancy_score=analysis.redundancy_score,
        content_type=analysis.content_type,
        is_partial=analysis.is_partial,
        tier="hot",
        engagement="none",
    )


def write_to_index(item: IndexItem) -> None:
    """Append item to index/{primary_category}.json."""
    cat = item.primary_category if item.primary_category in CATEGORIES else "other"
    items = storage.load_index(cat)
    # Avoid duplicates (re-runs are safe)
    if any(i.id == item.id for i in items):
        print(f"[indexer] Item {item.id} already in index — skipping.")
        return
    items.append(item)
    storage.save_index(cat, items)
    print(f"[indexer] Wrote '{item.title}' → index/{cat}.json  [{item.priority}]")


def mark_processed(link_id: str) -> None:
    """Mark a queue item as processed so it won't be re-processed next run."""
    queue = storage.load_queue()
    for item in queue:
        if item.id == link_id:
            item.processed = True
    storage.save_queue(queue)
