"""
CLI tool to add a link directly to the queue from the terminal.

Usage:
  python scripts/cli/add_link.py "https://example.com"
  python scripts/cli/add_link.py "https://example.com" --note "read this weekend"
  python scripts/cli/add_link.py "https://example.com" --source manual

Writes directly to queue/unprocessed.json (local file — no GitHub API needed).
The next ingest run will pick it up.
"""

import argparse
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.shared.schemas import LinkObject


def main() -> None:
    parser = argparse.ArgumentParser(description="Add a link to the PA-Agent queue.")
    parser.add_argument("url", help="URL to save")
    parser.add_argument("--note", "-n", default=None, help="Optional note")
    parser.add_argument("--source", "-s", default="manual", help="Source tag (default: manual)")
    args = parser.parse_args()

    link = LinkObject(
        url=args.url,
        source=args.source,
        note=args.note,
        saved_at=datetime.now(timezone.utc).isoformat(),
    )

    queue_path = "queue/unprocessed.json"
    os.makedirs("queue", exist_ok=True)

    existing = []
    if os.path.exists(queue_path):
        with open(queue_path, "r", encoding="utf-8") as f:
            existing = json.load(f)

    # Deduplicate by URL
    existing_urls = {item.get("url") for item in existing}
    if link.url in existing_urls:
        print(f"Already in queue: {link.url}")
        return

    existing.append(link.to_dict())

    with tempfile.NamedTemporaryFile("w", dir="queue", suffix=".tmp", delete=False, encoding="utf-8") as tmp:
        json.dump(existing, tmp, indent=2)
        tmp_path = tmp.name
    os.replace(tmp_path, queue_path)

    print(f"Added [{link.id}] {link.url}")
    if link.note:
        print(f"  Note: {link.note}")
    print(f"  Source: {link.source}")
    print(f"  Queue now has {len(existing)} unprocessed item(s).")


if __name__ == "__main__":
    main()
