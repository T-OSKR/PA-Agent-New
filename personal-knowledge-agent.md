# Personal Knowledge Agent — Project Spec
> Status: Pre-build. Architecture locked. Ready to code.

---

## Problem Statement

Links, videos, and articles get saved across platforms (bookmarks, Discord, browser) and never processed. Two compounding failures:
1. **Forgetting things exist** — no unified inbox, no reminders
2. **No prioritization** — outdated HN posts sit next to deep research papers with equal weight

The goal is a **systematic 12-hour pipeline** that ingests saved links, summarizes and tags them, prioritizes what to read vs skip, and delivers grouped digests — all through Discord, all automated via GitHub Actions.

---

## Core Design Principles

- **Git as database** — no external DB, all state lives in a private repo as JSON files
- **Source-agnostic input** — every link becomes the same internal object regardless of where it came from (Discord, Telegram, Chrome, manual). Source field tracks origin.
- **Reporter transparency** — every automated decision has a reason string and confidence score. Nothing is silently deleted or archived.
- **Nothing is ever truly deleted** — items move through tiers (hot → warm → cold), never purged permanently
- **Extensible by design** — v1 is Discord only, but input layer is built to accept any source without core changes

---

## System Architecture

```
You → Discord #inbox (drop raw URL + optional note)
           ↓
    GitHub Actions (cron every 12hr)
           ↓
    ┌─── INGEST ──────────────────────────────┐
    │  Poll Discord #inbox for new links       │
    │  Fetch URL content                       │
    │    Article     → full text extract       │
    │    YouTube     → transcript/caption only │
    │                  (no transcript = notify │
    │                   and skip, no halluc.)  │
    │    Paid/blocked → attempt, notify #fail  │
    │    Unknown      → best effort            │
    │  Claude API: summarize + tag + priority  │
    │  Write to queue → category index         │
    └──────────────────────────────────────────┘
           ↓
    ┌─── REPORTER ────────────────────────────┐
    │  Read full index                         │
    │  Poll Discord for reactions on posts     │
    │  Update engagement states                │
    │  Flag stale items (no reaction, aged)    │
    │  Detect redundancy clusters              │
    │  Promote items down storage tiers        │
    │  Update user_prefs.yaml (every 30 days)  │
    │  Write all decisions to audit log        │
    └──────────────────────────────────────────┘
           ↓
    ┌─── DIGEST ──────────────────────────────┐
    │  Build grouped digest from hot index     │
    │  Post new items to category channels     │
    │  Post rollup to #digest                  │
    │  Post reporter notes to #reporter        │
    │  Post failures to #failed                │
    └──────────────────────────────────────────┘
```

---

## Discord Server Structure

```
📁 SERVER: [your name]'s Brain

  Input
  -----
  #inbox          ← you drop everything here (raw URLs + optional note)

  Categories (auto-posted after processing)
  ------------------------------------------
  #ai
  #hacking
  #astrology
  #other

  System
  -------
  #digest         ← 12hr grouped rollup with priorities
  #reporter       ← librarian decisions, redundancy notes, audit
  #failed         ← paid blocks, YouTube no-transcript, dead links
```

You interact entirely inside Discord. Nothing else to open.

---

## Input Format

Drop a raw URL in #inbox. Note is optional.

```
https://simonwillison.net/2026/some-post/

https://youtu.be/abc123 watch this for RAG stuff

https://phrack.org/issues/71/1.html important before friday
```

Freeform. The bot extracts the URL and treats everything else as your note.

---

## Core Schemas

### Link Object (universal — same shape regardless of source)

```json
{
  "id": "uuid-v4",
  "url": "https://...",
  "source": "discord",
  "note": "optional freeform text you added",
  "saved_at": "2026-05-30T10:00:00Z",
  "processed": false
}
```

`source` can be: `discord`, `telegram`, `chrome`, `manual` — future sources slot in without schema changes.

---

### Index Item (after processing)

```json
{
  "id": "same uuid",
  "url": "https://...",
  "title": "fetched or inferred title",
  "gist": "2-3 line plain English summary",
  "primary_category": "hacking",
  "secondary_categories": ["ai"],
  "confidence": {
    "hacking": 81,
    "ai": 34,
    "astrology": 0,
    "other": 10
  },
  "priority": "READ",
  "priority_reason": "unique exploit writeup, nothing similar in index",
  "redundancy_score": 12,
  "content_type": "article",
  "source": "discord",
  "note": "important before friday",
  "saved_at": "2026-05-30T10:00:00Z",
  "processed_at": "2026-05-30T12:00:00Z",
  "engagement": "none",
  "engagement_updated_at": null,
  "age_reset_at": null,
  "tier": "hot",
  "discord_message_id": "for reaction polling",
  "discord_channel_id": "category channel it was posted to"
}
```

---

### Reporter Decision Log Entry

```json
{
  "timestamp": "2026-05-30T12:01:00Z",
  "item_id": "uuid",
  "action": "HOLD",
  "reason": "redundant with 3 unread ai items already in hot index",
  "confidence": 87,
  "triggered_by": "reporter_cron"
}
```

---

## Priority System

Claude assigns one of five priority levels per item:

| Priority | Meaning |
|----------|---------|
| `READ` | Unique angle, fresh, nothing similar in index |
| `SKIM` | Useful but overlaps with existing saved items |
| `SKIP` | Fully redundant, outdated, or covered better already |
| `HOLD` | Good content but queue is heavy in this category — snooze |
| `EXPIRED` | Time-sensitive content (HN post, news) older than ~5 days — archive |

Every priority has a `priority_reason` string. Never silent.

---

## Engagement States (Discord Reactions)

Each message posted to a category channel gets these reaction buttons appended:

| Reaction | Meaning | Reporter action |
|----------|---------|-----------------|
| ✅ Done | Processed, archive it | Move to warm tier |
| 🔁 Re-read | Keeping it, reset age timer | Reset `age_reset_at`, stay hot |
| ⭐ Important | Elevate, never auto-prune | Flag as `pinned`, immune to tier promotion |
| ❌ Skip | Not interested | Move to warm, log as negative signal |
| 🤔 Later | Acknowledge but snooze | Snooze 7 days, stay hot |

**No reaction + age > 30 days** = implicit skip signal. Item moves to warm tier. Never deleted.

**12hr reaction sync lag** — acceptable. Bot polls for reactions at cron time, not in real time.

---

## Tagging — Confidence-Based Cross-Topic Routing

Claude assigns percentage confidence per category. Rules:

- **≥ 60%** → primary category (where it posts)
- **≥ 30%** → secondary tag (metadata only, appears in digest label)
- **< 30%** → ignored

Example: AI-powered recon tool
```
hacking: 81%  → posts to #hacking (primary)
ai: 45%       → tagged secondary [ai]
other: 10%    → ignored
```

Cross-topic items post **once** to their primary channel. Secondary tags are visible in the digest and index. No duplicate posting.

Tagging will be fuzzy (~10% mis-tag rate expected). This is acceptable in v1. User can react ❌ to signal mis-tags — reporter learns from this pattern.

---

## Storage Tiers

| Tier | Age | In digests? | Location |
|------|-----|-------------|----------|
| Hot | 0–60 days | Yes | `/index/{category}.json` |
| Warm | 60–180 days | No | `/archive/warm/{category}.json` |
| Cold | 180d+ | No | `/archive/cold/YYYY-MM.json` |

Reporter promotes items down tiers automatically based on age + engagement. Audit log records every promotion with reason.

Cold archive is one compressed JSON blob per month. Repo stays clean long-term.

---

## Reporter — What It Does Every 12hr

1. **Reaction sync** — poll Discord for emoji reactions on all hot-tier posted messages, update `engagement` fields in index
2. **Stale detection** — flag items with no engagement older than 30 days
3. **Redundancy check** — detect clusters (e.g. 5 similar AI articles) and flag lowest-priority ones as HOLD
4. **Tier promotion** — move items to warm/cold based on age + engagement rules
5. **User prefs update** (every 30 days) — analyze reaction patterns, update `user_prefs.yaml`
6. **Audit log** — write every decision with reason, confidence, and trigger source
7. **Post to #reporter** — summary of what it did this cycle

---

## User Preferences File

`/audit/user_prefs.yaml` — updated by reporter every 30 days, editable manually anytime.

```yaml
user_preferences:
  tends_to_skip:
    - "beginner tutorials"
    - "press releases"
    - "listicles"
  tends_to_save_twice:
    - "long-form research papers"    # auto-reset age timer
    - "technical deep dives"
  high_value_sources:
    - "simonwillison.net"
    - "phrack.org"
  low_value_sources: []
  category_bias:
    hacking_ai_crossover: "prefer hacking as primary"
```

Reporter uses this to bias Claude's priority and routing decisions. Transparent, not magical.

---

## Repo File Structure

```
/
  queue/
    unprocessed.json          ← raw links waiting to be processed

  index/
    ai.json
    hacking.json
    astrology.json
    other.json

  archive/
    warm/
      ai.json
      hacking.json
      astrology.json
      other.json
    cold/
      2026-01.json
      2026-02.json
      ...

  audit/
    decisions.log             ← append-only reporter decision log
    user_prefs.yaml           ← learned + manual preferences

  .github/
    workflows/
      ingest.yml
      reporter.yml
      digest.yml

  README.md
```

---

## GitHub Actions Workflows

### `ingest.yml`
- **Trigger:** cron every 12hr + manual dispatch
- **Steps:**
  1. Poll Discord #inbox bot for new messages since last run
  2. Parse URLs + notes, write to `queue/unprocessed.json`
  3. For each unprocessed item: fetch content (article/YouTube/other)
  4. Call Claude API: summarize, tag with confidence, assign priority, check redundancy vs existing index
  5. Append to appropriate `index/{category}.json`
  6. Mark item as processed in queue
  7. Commit updated files back to repo

### `reporter.yml`
- **Trigger:** after `ingest.yml` completes
- **Steps:**
  1. Poll Discord for reactions on all hot-tier message IDs
  2. Update engagement fields in index
  3. Run stale detection, redundancy check, tier promotion
  4. Update `user_prefs.yaml` if 30-day cycle
  5. Append decisions to `audit/decisions.log`
  6. Commit changes

### `digest.yml`
- **Trigger:** after `reporter.yml` completes
- **Steps:**
  1. Read all hot-tier index files
  2. Separate new items (this cycle) from existing
  3. Post new items to their category channels with reaction buttons
  4. Build rollup digest grouped by category with priorities
  5. Post rollup to #digest (even if nothing new — systematic)
  6. Post reporter cycle summary to #reporter
  7. Post failures/blocked items to #failed

---

## Digest Format (what you see in #digest)

```
🧠 DIGEST — May 30, 2026 · 12:00

📁 AI  (3 new · 12 in queue)
  ✅ READ   — "Why RAG is dying" — fresh, unique angle
              [ai] · simonwillison.net
  👀 SKIM   — "GPT-5 benchmarks" — useful, overlaps 2 existing
              [ai] · techcrunch.com
  ⏭ SKIP   — "Intro to transformers" — 6 better ones already saved
              [ai] · medium.com

💻 HACKING  (1 new · 4 in queue)
  ✅ READ   — "New SSH exploit writeup" — fresh, time-sensitive
              [hacking · ai] · phrack.org

🔮 ASTROLOGY  (2 new · 2 in queue)
  ✅ READ   — "Saturn return deep dive" · astro.com
  ✅ READ   — "2026 outer planet transits" · cafeastrology.com

📦 OTHER  (0 new)

─────────────────────────────
🗂 Reporter: 2 items moved to warm · 1 redundancy cluster flagged
   See #reporter for details
```

---

## Failure Handling

All failures post to #failed with reason:

```
❌ FAILED — https://nytimes.com/article/...
   Reason: Paywall detected — could not extract content
   Action: Saved to index, marked content_type: paywalled
   → React ✅ to archive · ⭐ to keep as reminder
```

```
⚠️ NO TRANSCRIPT — https://youtu.be/abc123
   Reason: No captions/transcript available
   Action: Saved title only, no gist generated
   → React ✅ to archive · 🔁 to retry later
```

No silent failures. No hallucinated summaries.

---

## Claude API — Prompt Responsibility

Claude is called once per item during ingest with:
- The fetched content (or title-only if fetch failed)
- The current index state for redundancy checking
- The `user_prefs.yaml` for bias
- Instructions to return structured JSON: gist, category confidences, priority, priority_reason, redundancy_score

The prompt explicitly forbids hallucination on YouTube/paywalled content. If content is unavailable, Claude returns title-only gist flagged as `partial`.

---

## Build Order

Build in this sequence so the system is usable as early as possible:

| Step | Deliverable | System state after |
|------|------------|-------------------|
| 1 | Repo structure + placeholder JSONs + user_prefs.yaml | Skeleton ready |
| 2 | Discord bot — reads #inbox, writes to unprocessed.json via GitHub API | Input works |
| 3 | `ingest.yml` — processes queue through Claude, writes to index | Core loop works |
| 4 | `digest.yml` — reads index, posts to Discord channels | Usable end-to-end |
| 5 | `reporter.yml` — reaction sync, stale detection, tier promotion | Full system |
| 6 | User prefs learning — reaction pattern analysis | Self-improving |

After step 4 you have a working, usable system. Steps 5–6 are additive.

---

## Future Integrations (v2+)

All slot into the existing input layer via the source-agnostic Link object schema:

- **Telegram bot** — same schema, `source: telegram`
- **Chrome extension** — sends URL on bookmark, `source: chrome`
- **YouTube** — transcript fetch improves as API access is added
- **Pocket / Raindrop import** — bulk import existing backlog
- **Manual CLI** — script to drop links from terminal

No core changes required. Source field handles routing.

---

## Open Questions (deferred to v2)

- **Category drift** — reporter will flag when a new category seems warranted (e.g. 20+ links in "other" with same tag), but user decides. No auto-category creation.
- **Search** — no search UI in v1. Warm/cold archive is queryable by reading JSON. Proper search is a future Discord slash command.
- **Backlog migration** — existing bookmarks across platforms not in scope for v1. Bulk import is a separate one-time script.

---

*Last updated: 2026-05-30 · Status: Architecture locked, build ready*
