# PA-Agent — Personal Knowledge Agent

A fully automated personal knowledge pipeline. Drop links in Discord, get organized digests back every 12 hours — no manual curation, no forgotten tabs.

```
You → Discord #inbox → GitHub Actions (12hr) → LLM analysis → Discord channels + digest
```

**Git is the database.** No external services beyond Discord and your LLM of choice.

---

## Quick start

### 1. Create the Discord server

Follow [docs/discord-setup.md](docs/discord-setup.md) to create the server, bot, and get all channel IDs.

### 2. Add GitHub secrets

Go to your repo → Settings → Secrets and variables → Actions → New repository secret.

| Secret | Value |
|--------|-------|
| `DISCORD_BOT_TOKEN` | Your bot token |
| `DISCORD_INBOX_CHANNEL_ID` | #inbox channel ID |
| `DISCORD_AI_CHANNEL_ID` | #ai channel ID |
| `DISCORD_HACKING_CHANNEL_ID` | #hacking channel ID |
| `DISCORD_ASTROLOGY_CHANNEL_ID` | #astrology channel ID |
| `DISCORD_OTHER_CHANNEL_ID` | #other channel ID |
| `DISCORD_DIGEST_CHANNEL_ID` | #digest channel ID |
| `DISCORD_REPORTER_CHANNEL_ID` | #reporter channel ID |
| `DISCORD_FAILED_CHANNEL_ID` | #failed channel ID |
| `LLM_API_KEY` | Your LLM API key (leave blank until configured) |
| `LLM_API_BASE_URL` | Your LLM base URL (leave blank until configured) |
| `LLM_MODEL` | Model name e.g. `gpt-4o` (leave blank until configured) |

`GITHUB_TOKEN` is provided automatically by Actions — no setup needed.

### 3. Wire in your LLM

See [docs/llm-integration.md](docs/llm-integration.md). Until you do this, the system runs with a stub that marks everything `READ` with placeholder summaries — fully functional for testing.

### 4. Trigger the first run

Go to Actions → Ingest → Run workflow. This will:
1. Poll #inbox for any links you've already dropped
2. Process them through the LLM (or stub)
3. Trigger Reporter → Digest automatically
4. Post results to your Discord channels

After that, the pipeline runs automatically every 12 hours.

---

## How to use it

Drop a URL in `#inbox`. Note is optional:

```
https://simonwillison.net/2026/some-post/

https://youtu.be/abc123 watch this for RAG stuff

https://phrack.org/issues/71/1.html important before friday
```

React to posts in category channels:

| Reaction | Meaning |
|----------|---------|
| ✅ | Done — archive it |
| 🔁 | Re-read — reset age timer, keep in hot |
| ⭐ | Important — never auto-prune |
| ❌ | Skip — not interested |
| 🤔 | Later — snooze 7 days |

That's it. Everything else is automated.

---

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full data flow and storage tier diagram.

## Configuration

See [docs/configuration.md](docs/configuration.md) for every secret, env var, and threshold.

## LLM integration

See [docs/llm-integration.md](docs/llm-integration.md) to swap in your LLM.

## Discord setup

See [docs/discord-setup.md](docs/discord-setup.md) for step-by-step bot and server setup.

---

## Repo structure

```
queue/          raw links + pipeline state
index/          hot-tier processed items (by category)
archive/warm/   60–180 day items
archive/cold/   180d+ monthly blobs
audit/          decisions.log + user_prefs.yaml
scripts/        all pipeline code
  shared/       schemas, storage, config, discord client
  ingest/       discord reader, content fetcher, LLM interface
  reporter/     reaction sync, stale detection, tier promotion
  digest/       formatter and Discord poster
.github/workflows/  ingest.yml → reporter.yml → digest.yml
```

---

## Status

- [x] Step 1 — Repo skeleton
- [x] Step 2 — Discord input layer
- [x] Step 3 — Ingest pipeline (stub LLM)
- [x] Step 4 — Digest (end-to-end usable)
- [x] Step 5 — Reporter (reaction sync, tier promotion)
- [x] Step 6 — Self-improving preferences
- [ ] Wire in real LLM (see docs/llm-integration.md)
