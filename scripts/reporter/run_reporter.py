"""
Main entry point for the reporter workflow.

Orchestrates:
  1. Reaction sync — update engagement fields from Discord reactions
  2. Stale detection — flag items with no engagement > 30 days
  3. Redundancy check — flag duplicate clusters as HOLD
  4. Tier promotion — move items hot→warm→cold
  5. Prefs update — 30-day learning cycle (if due)
  6. Audit log — write all decisions
  7. Write reporter_summary.json for digest to pick up

Run via: python -m scripts.reporter.run_reporter
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.reporter.reaction_sync import sync_reactions
from scripts.reporter.stale_detector import detect_stale, detect_redundancy
from scripts.reporter.tier_promoter import promote_tiers
from scripts.reporter.prefs_updater import maybe_update_prefs
from scripts.reporter.audit_logger import log_decisions
from scripts.shared.schemas import DecisionLogEntry


def run() -> dict:
    print("[reporter] Starting reporter run.")
    all_decisions: list[DecisionLogEntry] = []

    # 1 — Reaction sync
    sync_reactions()

    # 2 — Stale detection
    stale_decisions = detect_stale()
    all_decisions.extend(stale_decisions)

    # 3 — Redundancy check
    redundancy_decisions = detect_redundancy()
    all_decisions.extend(redundancy_decisions)

    # 4 — Tier promotion
    tier_summary, tier_decisions = promote_tiers()
    all_decisions.extend(tier_decisions)

    # 5 — Prefs update (30-day cycle)
    prefs_summary = maybe_update_prefs()

    # 6 — Write all decisions to audit log
    log_decisions(all_decisions)

    # 7 — Build summary for digest
    summary = {
        "moved_to_warm":        tier_summary.get("moved_to_warm", 0),
        "moved_to_cold":        tier_summary.get("moved_to_cold", 0),
        "stale_flagged":        len(stale_decisions),
        "redundancy_clusters":  len(redundancy_decisions),
        "prefs_update":         prefs_summary,
        "decisions":            [d.to_dict() for d in all_decisions],
    }

    with open("queue/reporter_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(
        f"[reporter] Done. "
        f"warm={summary['moved_to_warm']} cold={summary['moved_to_cold']} "
        f"stale={summary['stale_flagged']} redundancy={summary['redundancy_clusters']}"
    )
    return summary


if __name__ == "__main__":
    run()
