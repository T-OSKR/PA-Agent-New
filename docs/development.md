# Development Guide

## Project structure

```
PA-Agent/
├── scripts/          Python pipeline (GitHub Actions)
│   ├── shared/       schemas, storage, config, Discord client
│   ├── ingest/       all ingest sources + LLM interface
│   ├── reporter/     reaction sync, stale detection, tier promotion
│   ├── digest/       formatter and Discord poster
│   └── cli/          local CLI tools and importers
├── web/              Next.js web app (Vercel)
│   ├── app/          pages and API routes
│   ├── lib/          shared utilities, types, GitHub client, auth
│   └── components/   (add reusable components here)
├── .github/workflows/ GitHub Actions
├── index/            hot-tier JSON (git database)
├── archive/          warm + cold JSON
├── queue/            unprocessed links + pipeline state
└── audit/            decisions log + user prefs + source configs
```

---

## Running the Python pipeline locally

```bash
# Install dependencies
pip install -r requirements.txt

# Set required env vars (or use a .env file with python-dotenv)
export DISCORD_BOT_TOKEN=...
export DISCORD_INBOX_CHANNEL_ID=...
# ... all other channel IDs
export GITHUB_TOKEN=...
export GITHUB_REPOSITORY=Abhinav-143x/PA-Agent

# Add a link manually (no secrets needed)
python scripts/cli/add_link.py "https://example.com" --note "test"

# Run ingest (processes queue through LLM stub)
python -m scripts.ingest.run_ingest

# Run reporter
python -m scripts.reporter.run_reporter

# Run digest (posts to Discord)
python -m scripts.digest.run_digest
```

---

## Running the web app locally

```bash
cd web
cp .env.local.example .env.local
# Edit .env.local with your values

npm install
npm run dev
# Open http://localhost:3000
```

Type-check:
```bash
npm run type-check
```

---

## Adding a new ingest source

1. Create `scripts/ingest/my_source.py` with a `poll_my_source() -> list[LinkObject]` function
2. Add optional config vars to `scripts/shared/config.py` using `_optional(...)`
3. Call `poll_my_source()` inside `_poll_all_sources()` in `scripts/ingest/run_ingest.py`
4. Add secrets to `.github/workflows/ingest.yml` env block
5. Document in `docs/v2-sources.md`

---

## Wiring in a real LLM

See `docs/llm-integration.md`. Summary:
1. Create `scripts/ingest/llm_<provider>.py` subclassing `LLMClient`
2. Implement `analyze_item()` — see the interface contract in `llm_interface.py`
3. Change one import line in `scripts/ingest/run_ingest.py`
4. Add `LLM_API_KEY`, `LLM_API_BASE_URL`, `LLM_MODEL` secrets to GitHub Actions

---

## Adding a new category

Categories are defined in one place: `scripts/shared/schemas.py`:

```python
CATEGORIES = ["ai", "hacking", "astrology", "other"]
```

When you add a category:
1. Add it to `CATEGORIES` in `schemas.py`
2. Add it to `CATEGORY_CONFIG` in `web/lib/utils.ts`
3. Add it to `CATEGORIES` in `web/lib/types.ts`
4. Create `index/{category}.json` → `[]`
5. Create `archive/warm/{category}.json` → `[]`
6. Create a Discord channel and add its ID as a secret
7. Add the channel to `CATEGORY_CHANNELS` in `scripts/shared/config.py`

---

## Schema changes

When adding fields to `IndexItem`:

1. Add the field to `scripts/shared/schemas.py` (Python dataclass)
2. Add it to `from_dict()` with a safe default
3. Mirror it in `web/lib/types.ts` (TypeScript interface)
4. Existing JSON files will work — `from_dict()` uses `.get()` with defaults everywhere

---

## Deployment

**Python pipeline:** GitHub Actions — no deployment needed. Runs on cron.

**Web app:** Vercel. See `web/DEPLOY.md`.

Every push to `main` auto-deploys the web app via Vercel's GitHub integration.

---

## Secrets reference

| Secret | Used by | Required |
|--------|---------|----------|
| `DISCORD_BOT_TOKEN` | All workflows | Yes |
| `DISCORD_*_CHANNEL_ID` (×8) | ingest, digest | Yes |
| `GITHUB_TOKEN` | All workflows (auto) | Auto |
| `LLM_API_KEY` | ingest | When LLM wired |
| `LLM_API_BASE_URL` | ingest | When LLM wired |
| `LLM_MODEL` | ingest | When LLM wired |
| `TELEGRAM_BOT_TOKEN` | ingest | When Telegram enabled |
| `TELEGRAM_CHAT_ID` | ingest | When Telegram enabled |
| `REDDIT_CLIENT_ID` | reddit_poll | When Reddit enabled |
| `REDDIT_CLIENT_SECRET` | reddit_poll | When Reddit enabled |
| `REDDIT_USERNAME` | reddit_poll | When Reddit enabled |
| `REDDIT_PASSWORD` | reddit_poll | When Reddit enabled |
| `YOUTUBE_API_KEY` | ingest | When YouTube enabled |
| `API_TOKEN` | Vercel web app | Yes |
| `SESSION_SECRET` | Vercel web app | Yes |
| `GITHUB_REPO` | Vercel web app | Yes |

---

## Common issues

**Ingest runs but nothing appears in Discord**
→ Digest workflow may not have triggered. Check Actions tab — reporter and digest run after ingest via `workflow_run` triggers. Trigger digest manually if needed.

**Web app shows 401 on all requests**
→ `API_TOKEN` or `SESSION_SECRET` not set in Vercel env vars, or session cookie expired. Log out and log back in.

**GitHub API 409 conflict on write**
→ Two processes wrote to the same file simultaneously. The web app retries automatically. If it persists, check if a workflow run is in progress.

**Reddit poll fails with 401**
→ Reddit credentials are wrong, or the app type is not set to "script". Re-check at reddit.com/prefs/apps.

**YouTube monitor finds no videos**
→ Check that `audit/youtube_subscriptions.yaml` has valid channel IDs (not @handles). Use the page source method to find the real channel ID.
