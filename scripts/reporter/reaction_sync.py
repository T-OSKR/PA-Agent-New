"""
Polls Discord for emoji reactions on all hot-tier posted messages.
Updates engagement fields in the index.
"""

from datetime import datetime, timezone

from scripts.shared import config, storage
from scripts.shared import discord_client as dc
from scripts.shared.schemas import IndexItem, CATEGORIES


def sync_reactions() -> list[IndexItem]:
    """
    For every hot-tier item that has a discord_message_id, fetch reactions
    and update the engagement field. Returns all updated items.
    """
    updated = []

    for cat in CATEGORIES:
        items = storage.load_index(cat)
        changed = False

        for item in items:
            if not item.discord_message_id or not item.discord_channel_id:
                continue

            engagement = _resolve_engagement(item)
            if engagement != item.engagement:
                print(f"[reaction_sync] {item.id[:8]} engagement: {item.engagement} → {engagement}")
                item.engagement = engagement
                item.engagement_updated_at = datetime.now(timezone.utc).isoformat()
                changed = True

                # 🔁 Re-read resets the age timer
                if engagement == "re-read":
                    item.age_reset_at = datetime.now(timezone.utc).isoformat()

            updated.append(item)

        if changed:
            storage.save_index(cat, items)

    print(f"[reaction_sync] Synced reactions for {len(updated)} item(s).")
    return updated


def _resolve_engagement(item: IndexItem) -> str:
    """
    Poll Discord for all 5 reactions on this item's message.
    Priority order: pinned > done > skip > re-read > later > none
    (pinned is sticky — once set, only explicit removal changes it)
    """
    if item.engagement == "pinned":
        # Still check if ⭐ reaction is present; if removed, fall through
        users = dc.get_reactions(item.discord_channel_id, item.discord_message_id, "⭐")
        if users:
            return "pinned"

    reactions_found = {}
    for emoji, state in config.REACTION_MAP.items():
        try:
            users = dc.get_reactions(item.discord_channel_id, item.discord_message_id, emoji)
            if users:
                reactions_found[state] = True
        except Exception as e:
            print(f"[reaction_sync] Warning: could not fetch {emoji} for {item.id[:8]}: {e}")

    # Priority resolution when multiple reactions exist
    for state in ("pinned", "done", "skip", "re-read", "later"):
        if reactions_found.get(state):
            return state

    return item.engagement  # no change
