"""
Main entry point for the digest workflow.

Orchestrates:
  1. Load reporter summary (if available)
  2. Build digest payload
  3. Post to Discord
  4. Persist message IDs back to index
  5. Clean up ingest_summary.json

Run via: python -m scripts.digest.run_digest
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.digest.digest_builder import build
from scripts.digest.discord_poster import post, persist_message_ids


def run() -> None:
    print("[digest] Starting digest run.")

    # Load reporter summary written by run_reporter.py (optional)
    reporter_summary = None
    reporter_summary_path = "queue/reporter_summary.json"
    if os.path.exists(reporter_summary_path):
        with open(reporter_summary_path, "r", encoding="utf-8") as f:
            reporter_summary = json.load(f)
        print("[digest] Loaded reporter summary.")

    payload = build(reporter_summary=reporter_summary)
    updated = post(payload)
    persist_message_ids(updated)

    # Clean up ephemeral summary files
    for path in (reporter_summary_path, "queue/ingest_summary.json"):
        if os.path.exists(path):
            os.remove(path)

    print("[digest] Done.")


if __name__ == "__main__":
    run()
