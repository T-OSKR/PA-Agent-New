"""
Main entry point for the ingest workflow.

Orchestrates:
  1. Poll all configured sources → new links into queue
       - Discord #inbox (always)
       - Telegram (if TELEGRAM_BOT_TOKEN is set)
       - YouTube (if YOUTUBE_API_KEY is set)
       - Reddit is polled separately via reddit_poll.yml workflow
  2. Process each unprocessed queue item:
       fetch content → LLM analysis → write to index
  3. Collect failures for digest
  4. Write ingest_summary.json for digest to pick up

Run via: python -m scripts.ingest.run_ingest
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.shared import storage, config
from scripts.shared.schemas import CATEGORIES
from scripts.ingest import discord_reader
from scripts.ingest.content_fetcher import fetch
from scripts.ingest.indexer import build_index_item, write_to_index, mark_processed, _pick_primary

# ── LLM client swap point ────────────────────────────────────────────────────
# To use a real LLM, replace this import with your implementation:
#   from scripts.ingest.llm_openai import OpenAILLMClient as LLMClientClass
from scripts.ingest.llm_stub import StubLLMClient as LLMClientClass
# ─────────────────────────────────────────────────────────────────────────────


def _context_items(primary_category: str) -> list[dict]:
    items = storage.load_index(primary_category)
    recent = sorted(items, key=lambda i: i.saved_at, reverse=True)
    return [i.to_dict() for i in recent[:config.LLM_REDUNDANCY_CONTEXT_LIMIT]]


def _poll_all_sources() -> None:
    """Poll every configured source and append new links to the queue."""

    # Discord — always enabled
    new_links = discord_reader.poll_inbox()
    discord_reader.append_to_queue(new_links)

    # Telegram — enabled when token is set
    if config.TELEGRAM_BOT_TOKEN:
        try:
            from scripts.ingest.telegram_reader import poll_telegram
            tg_links = poll_telegram()
            discord_reader.append_to_queue(tg_links)
        except Exception as e:
            print(f"[run_ingest] Telegram poll failed: {e}", file=sys.stderr)

    # YouTube — enabled when API key is set
    if config.YOUTUBE_API_KEY:
        try:
            from scripts.ingest.youtube_monitor import poll_youtube
            yt_links = poll_youtube()
            discord_reader.append_to_queue(yt_links)
        except Exception as e:
            print(f"[run_ingest] YouTube poll failed: {e}", file=sys.stderr)

    # Reddit is polled by reddit_poll.yml on its own 6hr schedule
    # and writes directly to queue/unprocessed.json — no call needed here.


def run() -> dict:
    print("[ingest] Starting ingest run.")
    llm = LLMClientClass()
    user_prefs = storage.load_user_prefs()

    # Step 1 — poll all sources
    _poll_all_sources()

    # Step 2 — process queue
    queue = storage.load_queue()
    unprocessed = [item for item in queue if not item.processed]
    print(f"[ingest] {len(unprocessed)} item(s) to process.")

    processed_count = 0
    failed_items = []

    for link in unprocessed:
        print(f"[ingest] Processing: {link.url}")
        try:
            fetch_result = fetch(link.url)

            # First pass to get category, then second pass with proper context
            analysis = llm.analyze_item(
                fetch_result=fetch_result,
                note=link.note,
                existing_index=_context_items("other"),
                user_prefs=user_prefs,
            )

            primary_guess = _pick_primary(analysis.category_confidence)
            if primary_guess != "other":
                analysis = llm.analyze_item(
                    fetch_result=fetch_result,
                    note=link.note,
                    existing_index=_context_items(primary_guess),
                    user_prefs=user_prefs,
                )

            item = build_index_item(link, fetch_result, analysis)
            write_to_index(item)
            mark_processed(link.id)
            processed_count += 1

            if fetch_result.content_type in ("video_no_transcript", "paywalled", "fetch_failed"):
                failed_items.append({
                    "url": link.url,
                    "content_type": fetch_result.content_type,
                    "error": fetch_result.fetch_error or "",
                    "title": fetch_result.title or "",
                })

        except Exception as e:
            print(f"[ingest] ERROR processing {link.url}: {e}", file=sys.stderr)
            failed_items.append({
                "url": link.url,
                "content_type": "fetch_failed",
                "error": str(e),
                "title": "",
            })
            mark_processed(link.id)

    summary = {
        "processed": processed_count,
        "failed": len(failed_items),
        "failed_items": failed_items,
    }
    print(f"[ingest] Done. processed={processed_count} failed={len(failed_items)}")

    with open("queue/ingest_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    run()
