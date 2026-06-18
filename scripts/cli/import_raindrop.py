"""
Bulk import links from a Raindrop.io CSV or JSON export.

Usage:
  python scripts/cli/import_raindrop.py export.csv
  python scripts/cli/import_raindrop.py export.json
  python scripts/cli/import_raindrop.py export.csv --dry-run

Export from Raindrop: Settings → Backup → Export (CSV or JSON).
"""

import argparse
import csv
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.shared.schemas import LinkObject


def parse_raindrop_csv(path: str) -> list[LinkObject]:
    links = []
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            url = (row.get("url") or row.get("link") or "").strip()
            if not url.startswith("http"):
                continue
            title   = (row.get("title") or "").strip()
            note    = (row.get("note") or row.get("excerpt") or "").strip() or None
            created = row.get("created") or row.get("date") or ""
            try:
                saved_at = datetime.fromisoformat(created.replace("Z", "+00:00")).isoformat()
            except Exception:
                saved_at = datetime.now(timezone.utc).isoformat()

            links.append(LinkObject(
                url=url,
                source="raindrop",
                note=f"{title} — {note}" if title and note else (title or note),
                saved_at=saved_at,
            ))
    return links


def parse_raindrop_json(path: str) -> list[LinkObject]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Raindrop JSON export is either a list or {"items": [...]}
    items = data if isinstance(data, list) else data.get("items", [])
    links = []

    for item in items:
        url = (item.get("link") or item.get("url") or "").strip()
        if not url.startswith("http"):
            continue
        title   = item.get("title", "")
        note    = item.get("note") or item.get("excerpt") or ""
        created = item.get("created") or item.get("lastUpdate") or ""
        try:
            saved_at = datetime.fromisoformat(created.replace("Z", "+00:00")).isoformat()
        except Exception:
            saved_at = datetime.now(timezone.utc).isoformat()

        links.append(LinkObject(
            url=url,
            source="raindrop",
            note=f"{title} — {note}" if title and note else (title or note or None),
            saved_at=saved_at,
        ))
    return links


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Raindrop.io export into PA-Agent queue.")
    parser.add_argument("export_file", help="Path to Raindrop CSV or JSON export")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing")
    args = parser.parse_args()

    if not os.path.exists(args.export_file):
        print(f"ERROR: File not found: {args.export_file}")
        sys.exit(1)

    ext = os.path.splitext(args.export_file)[1].lower()
    if ext == ".csv":
        new_links = parse_raindrop_csv(args.export_file)
    elif ext == ".json":
        new_links = parse_raindrop_json(args.export_file)
    else:
        print(f"ERROR: Unsupported file type '{ext}'. Use .csv or .json.")
        sys.exit(1)

    print(f"Found {len(new_links)} link(s) in export.")

    queue_path = "queue/unprocessed.json"
    os.makedirs("queue", exist_ok=True)

    existing = []
    if os.path.exists(queue_path):
        with open(queue_path, "r", encoding="utf-8") as f:
            existing = json.load(f)

    existing_urls = {item.get("url") for item in existing}
    to_add  = [l for l in new_links if l.url not in existing_urls]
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
