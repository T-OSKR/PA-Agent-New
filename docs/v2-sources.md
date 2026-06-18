# v2 Ingest Sources

All sources produce the same `LinkObject` schema and feed into the same processing queue. Adding a new source never requires changes to the ingest, reporter, or digest pipelines.

---

## Discord (v1 — always active)

Drop a URL in `#inbox`. Note is optional.

```
https://example.com/article
https://youtu.be/abc123 watch this for RAG stuff
```

**Setup:** See `docs/discord-setup.md`.
**State:** `queue/state.json` → `last_inbox_message_id`
**Secret:** `DISCORD_BOT_TOKEN`, `DISCORD_INBOX_CHANNEL_ID`

---

## Telegram

Drop a URL in your configured Telegram chat. Same freeform format as Discord.

**Setup:**
1. Create a bot via [@BotFather](https://t.me/BotFather) → `/newbot` → copy the token
2. Add the bot to your private chat or group
3. Get your chat ID: message the bot, then visit `https://api.telegram.org/bot<TOKEN>/getUpdates` — look for `"chat":{"id":...}`
4. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` as GitHub Actions secrets

**State:** `queue/telegram_state.json` → `last_update_id`
**Secrets:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
**Runs:** During the main ingest workflow (every 12hr)

---

## Reddit

Monitors subreddits and/or your saved posts for new links.

**Setup:**
1. Go to [reddit.com/prefs/apps](https://reddit.com/prefs/apps) → Create App → type: **script**
2. Note the client ID (under the app name) and client secret
3. Set all four Reddit secrets in GitHub Actions
4. Edit `audit/reddit_config.yaml` to add subreddits or enable saved posts

**Config file (`audit/reddit_config.yaml`):**
```yaml
saved_posts: false          # set true to sync your Reddit saved posts
subreddits:
  - name: MachineLearning
    mode: hot               # hot | new | rising
    limit: 25
  - name: netsec
    mode: new
    limit: 25
```

**State:** `queue/reddit_state.json` → `seen_fullnames` (list of post IDs)
**Secrets:** `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USERNAME`, `REDDIT_PASSWORD`
**Runs:** Separate `reddit_poll.yml` workflow every 6 hours (independent of main ingest)

**Note on link posts vs self posts:** For link posts (external URL), the linked URL is saved. For self posts (text), the Reddit permalink is saved.

---

## YouTube

Monitors channels and playlists for new videos. Uses YouTube Data API v3 (free, 10,000 units/day — checking 10 channels costs ~100 units).

**Setup:**
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a project → Enable **YouTube Data API v3**
3. Create credentials → API key (no OAuth needed — public data only)
4. Set `YOUTUBE_API_KEY` as a GitHub Actions secret
5. Edit `audit/youtube_subscriptions.yaml` to add channels/playlists

**Config file (`audit/youtube_subscriptions.yaml`):**
```yaml
channels:
  - id: UCxxxxxxxxxxxxxxxxxxxxxx    # channel ID (not @handle)
    name: "Channel Name"

playlists:
  - id: PLxxxxxxxxxxxxxxxxxxxxxx    # playlist ID from URL ?list=...
    name: "Playlist Name"
```

**Finding a channel ID:** Go to the channel → View Page Source → search for `"channelId"`.

**State:** `queue/youtube_state.json` → `channel_{id}` and `playlist_{id}` keys (last seen video ID)
**Secret:** `YOUTUBE_API_KEY`
**Runs:** During the main ingest workflow (every 12hr)

---

## Web form

Submit a URL from the browser at `/submit` on your deployed Vercel app.

No setup needed beyond deploying the web app. Auth is required (same session cookie as the dashboard).

---

## Bookmarklet

Click a bookmark in your browser bar to save the current page instantly.

**Setup:**
1. Go to `/submit` on your deployed app
2. Find the bookmarklet section
3. Replace `YOUR_TOKEN` in the code with your `API_TOKEN`
4. Drag the button to your bookmarks bar

The bookmarklet calls `POST /api/intake` with `source: "bookmarklet"` and an optional note prompt.

---

## CLI

Add links from the terminal. Writes directly to `queue/unprocessed.json` (local file — no GitHub API needed).

```bash
# Basic
python scripts/cli/add_link.py "https://example.com"

# With note
python scripts/cli/add_link.py "https://example.com" --note "read this weekend"

# With custom source tag
python scripts/cli/add_link.py "https://example.com" --source manual
```

---

## Pocket import (one-shot)

Import your entire Pocket backlog from an HTML export.

```bash
# Export from: getpocket.com/export → download ril_export.html
python scripts/cli/import_pocket.py ril_export.html

# Preview without writing
python scripts/cli/import_pocket.py ril_export.html --dry-run
```

Deduplicates against existing queue URLs. Prints a summary: `Added 847 links (skipped 23 duplicates)`.

---

## Raindrop.io import (one-shot)

Import from a Raindrop CSV or JSON export.

```bash
# Export from: Raindrop Settings → Backup → Export
python scripts/cli/import_raindrop.py export.csv
python scripts/cli/import_raindrop.py export.json

# Preview
python scripts/cli/import_raindrop.py export.csv --dry-run
```

---

## Adding a new source

1. Create `scripts/ingest/my_source_reader.py`
2. Implement a `poll_my_source() -> list[LinkObject]` function
3. Return `LinkObject(url=..., source="my_source", note=..., saved_at=...)`
4. In `scripts/ingest/run_ingest.py`, add a call to `poll_my_source()` inside `_poll_all_sources()`
5. Add any required secrets to `scripts/shared/config.py` as `_optional(...)` vars
6. Add the secrets to `.github/workflows/ingest.yml`

The rest of the pipeline (fetch, LLM, index, digest, reporter) requires zero changes.
