"""
Bulk import links from a Pocket HTML export.

Usage:
  python scripts/cli/import_pocket.py pocket_export.html
  python scripts/cli/import_pocket.py pocket_export.html --dry-run

Pocket exports an HTML file (ril_export.html) from getpocket.com/export.
This script parses it and bulk-appends LinkObjects to queue/unprocessed.json.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.shared.schemas import LinkObject


def parse_pocket_export(html_path: str) -> list[LinkObject]:
    with open(html_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    links = []
    for a in soup.find_all("a", href=True):
        url = a["href"].strip()
        if not url.startswith("http"):
            continue
        title = a.get_text(strip=True)
        # Pocket exports include time_added as a Unix timestamp attribute
        time_added = a.get("time_added")
        if time_added:
            try:
                saved_at = datetime.fromtimestamp(int(time_added), tz=timezone.utc).isoformat()
            except Exception:
                saved_at = datetime.now(timezone.utc).isoformat()
        else:
            saved_at = datetime.now(timezone.utc).isoformat()

        links.append(LinkObject(
            url=url,
            source="pocket",
            note=title if title else None,
            saved_at=saved_at,
        ))

    return links


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Pocket export into PA-Agent queue.")
    parser.add_argument("html_file", help="Path to Pocket HTML export (ril_export.html)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing")
    args = parser.parse_args()

    if not os.path.exists(args.html_file):
        print(f"ERROR: File not found: {args.html_file}")
        sys.exit(1)

    print(f"Parsing {args.html_file}...")
    new_links = parse_pocket_export(args.html_file)
    print(f"Found {len(new_links)} link(s) in export.")

    queue_path = "queue/unprocessed.json"
    os.makedirs("queue", exist_ok=True)

    existing = []
    if os.path.exists(queue_path):
        with open(queue_path, "r", encoding="utf-8") as f:
            existing = json.load(f)

    existing_urls = {item.get("url") for item in existing}
    to_add = [l for l in new_links if l.url not in existing_urls]
    skipped = len(new_links) - len(to_add)

    print(f"Adding {len(to_add)} new link(s) (skipping {skipped} duplicates).")

    if args.dry_run:
        print("[dry-run] No changes written.")
        for l in to_add[:10]:
            print(f"  {l.url}")
        if len(to_add) > 10:
            print(f"  ... and {len(to_add) - 10} more")
        return

    existing.extend(l.to_dict() for l in to_add)

    with tempfile.NamedTemporaryFile("w", dir="queue", suffix=".tmp", delete=False, encoding="utf-8") as tmp:
        json.dump(existing, tmp, indent=2)
        tmp_path = tmp.name
    os.replace(tmp_path, queue_path)

    print(f"Done. Queue now has {len(existing)} item(s).")


if __name__ == "__main__":
    main()
