# Configuration

All configuration is via GitHub Actions secrets and environment variables. No config files to edit — everything is in the repo's secret store.

---

## Required secrets

Add these at: repo → Settings → Secrets and variables → Actions → New repository secret

### Discord

| Secret | Description | How to get it |
|--------|-------------|---------------|
| `DISCORD_BOT_TOKEN` | Bot authentication token | Discord Developer Portal → Your App → Bot → Token |
| `DISCORD_INBOX_CHANNEL_ID` | #inbox channel ID | Right-click channel → Copy Channel ID (needs Developer Mode) |
| `DISCORD_AI_CHANNEL_ID` | #ai channel ID | Same |
| `DISCORD_HACKING_CHANNEL_ID` | #hacking channel ID | Same |
| `DISCORD_ASTROLOGY_CHANNEL_ID` | #astrology channel ID | Same |
| `DISCORD_OTHER_CHANNEL_ID` | #other channel ID | Same |
| `DISCORD_DIGEST_CHANNEL_ID` | #digest channel ID | Same |
| `DISCORD_REPORTER_CHANNEL_ID` | #reporter channel ID | Same |
| `DISCORD_FAILED_CHANNEL_ID` | #failed channel ID | Same |

**Enable Developer Mode in Discord:** User Settings → Advanced → Developer Mode → ON

### LLM (add when ready — leave blank to use stub)

| Secret | Description | Example |
|--------|-------------|---------|
| `LLM_API_KEY` | API key for your LLM provider | `sk-...` |
| `LLM_API_BASE_URL` | Base URL for the API | `https://api.openai.com/v1` |
| `LLM_MODEL` | Model name to use | `gpt-4o`, `claude-3-5-sonnet-20241022` |

### GitHub (automatic)

`GITHUB_TOKEN` is injected automatically by Actions. No setup needed.

---

## Optional environment variables

These have sensible defaults and rarely need changing. Set them as secrets if you want to override.

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_MODEL` | `gpt-4o` | Model name passed to LLM client |

---

## Tunable constants

These live in `scripts/shared/config.py`. Edit the file directly to change them.

| Constant | Default | Description |
|----------|---------|-------------|
| `HOT_MAX_DAYS` | 60 | Days before hot→warm promotion |
| `WARM_MAX_DAYS` | 180 | Days before warm→cold promotion |
| `STALE_DAYS` | 30 | Days with no engagement before stale flag |
| `SNOOZE_DAYS` | 7 | Days to snooze on 🤔 Later reaction |
| `PRIMARY_THRESHOLD` | 60 | Min confidence % to be primary category |
| `SECONDARY_THRESHOLD` | 30 | Min confidence % to appear as secondary tag |
| `REDUNDANCY_HOLD_THRESHOLD` | 70 | Min redundancy_score to trigger HOLD |
| `LLM_REDUNDANCY_CONTEXT_LIMIT` | 50 | Max items sent to LLM for redundancy check |
| `PREFS_UPDATE_DAYS` | 30 | Days between automatic prefs updates |
| `PREFS_MIN_SIGNAL` | 3 | Min occurrences before a pattern is learned |

---

## Discord bot permissions

The bot needs these permissions (set when creating the invite link):

- **Read Messages / View Channels** — to poll #inbox
- **Send Messages** — to post to category channels, #digest, #reporter, #failed
- **Add Reactions** — to add ✅🔁⭐❌🤔 buttons to posts
- **Read Message History** — to fetch reactions on old posts

**Privileged intents** (must be enabled in Developer Portal → Bot → Privileged Gateway Intents):
- **Message Content Intent** — required to read message text from #inbox

Without Message Content Intent, the bot connects successfully but returns empty message content — a silent failure that's easy to miss.

---

## Cron schedule

The ingest workflow runs at `0 */12 * * *` — midnight and noon UTC. To change this, edit `.github/workflows/ingest.yml`:

```yaml
on:
  schedule:
    - cron: "0 */12 * * *"   # change this line
```

Reporter and digest run automatically after ingest completes via `workflow_run` triggers.
