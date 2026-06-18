# Architecture

## Data flow

```
You → Discord #inbox (drop raw URL + optional note)
           │
           ▼
    ┌─── INGEST (every 12hr) ─────────────────────────┐
    │  1. Poll #inbox for new messages                  │
    │  2. Parse URL + note → LinkObject                 │
    │  3. Write to queue/unprocessed.json               │
    │  4. For each unprocessed item:                    │
    │       fetch content (article / YouTube / other)   │
    │       call LLM → gist, tags, priority             │
    │       write IndexItem to index/{category}.json    │
    │  5. Commit all changes to repo                    │
    └──────────────────────────────────────────────────┘
           │
           ▼
    ┌─── REPORTER ────────────────────────────────────┐
    │  1. Poll Discord reactions on all hot messages    │
    │  2. Update engagement fields in index             │
    │  3. Flag stale items (no engagement > 30 days)    │
    │  4. Detect redundancy clusters → HOLD             │
    │  5. Promote items: hot→warm→cold                  │
    │  6. Update user_prefs.yaml (every 30 days)        │
    │  7. Write all decisions to audit/decisions.log    │
    │  8. Commit changes                                │
    └──────────────────────────────────────────────────┘
           │
           ▼
    ┌─── DIGEST ──────────────────────────────────────┐
    │  1. Read hot index, separate new vs existing      │
    │  2. Post new items to category channels           │
    │     (with ✅🔁⭐❌🤔 reaction buttons)            │
    │  3. Post rollup to #digest                        │
    │  4. Post reporter summary to #reporter            │
    │  5. Post failures to #failed                      │
    │  6. Persist discord_message_id back to index      │
    │  7. Commit changes                                │
    └──────────────────────────────────────────────────┘
```

Workflows chain via `workflow_run`: ingest → reporter → digest. Each commits before the next reads.

---

## Storage tiers

```
                    saved_at
                       │
                       ▼
              ┌─────────────────┐
              │   HOT TIER      │  0–60 days
              │  index/*.json   │  appears in digests
              └────────┬────────┘
                       │  age > 60d OR engagement=done/skip
                       ▼
              ┌─────────────────┐
              │   WARM TIER     │  60–180 days
              │ archive/warm/   │  not in digests
              └────────┬────────┘
                       │  age > 180d
                       ▼
              ┌─────────────────┐
              │   COLD TIER     │  180d+
              │ archive/cold/   │  monthly blobs
              │  YYYY-MM.json   │  never deleted
              └─────────────────┘
```

`pinned` items (⭐) are immune to tier promotion at every stage.

---

## Item lifecycle

```
LinkObject (queue/unprocessed.json)
    │  ingest: fetch + LLM
    ▼
IndexItem (index/{category}.json, tier=hot)
    │  digest: post to Discord
    ▼
IndexItem (discord_message_id filled in)
    │  reporter: reaction sync
    ▼
IndexItem (engagement updated)
    │  reporter: tier promotion
    ▼
archive/warm/{category}.json  →  archive/cold/YYYY-MM.json
```

Nothing is ever deleted. Every state transition is logged in `audit/decisions.log`.

---

## LLM call

Called once per item during ingest with:
- Fetched content (or title-only if unavailable)
- Up to 50 recent same-category items for redundancy context
- `user_prefs.yaml` for priority/routing bias

Returns structured JSON: gist, category confidences, priority, priority_reason, redundancy_score.

The LLM is abstracted behind `scripts/ingest/llm_interface.py`. See [llm-integration.md](llm-integration.md).

---

## Reaction sync lag

Reactions are polled at cron time (every 12hr), not in real time. A reaction you add now will be reflected in the next reporter run. This is intentional — no persistent bot process needed.

---

## Redundancy scoring

The LLM assigns a `redundancy_score` (0–100) per item based on similarity to existing index items. The reporter uses this score to detect clusters and flag lower-priority items as HOLD when the queue is heavy in a category.

Threshold: items with `redundancy_score >= 70` are candidates for HOLD.
