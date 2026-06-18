# API Reference

The web app exposes a REST API under `/api/`. All endpoints require authentication via either:
- **Session cookie** (set by logging in at `/login`)
- **Bearer token** in the `Authorization` header: `Authorization: Bearer YOUR_API_TOKEN`

---

## Authentication

### `POST /api/auth/login`

Exchange your API token for a session cookie.

**Body:**
```json
{ "token": "your-api-token" }
```

**Response:**
```json
{ "ok": true }
```
Sets an httpOnly session cookie valid for 30 days.

---

### `POST /api/auth/logout`

Clear the session cookie.

**Response:** `{ "ok": true }`

---

## Items

### `GET /api/items`

List items from the hot index (and optionally warm archive).

**Query params:**

| Param | Type | Description |
|-------|------|-------------|
| `category` | string | Filter by category: `ai`, `hacking`, `astrology`, `other` |
| `priority` | string | Filter by priority: `READ`, `SKIM`, `SKIP`, `HOLD`, `EXPIRED` |
| `engagement` | string | Filter by engagement: `none`, `done`, `re-read`, `pinned`, `skip`, `later` |
| `tier` | string | Filter by tier: `hot`, `warm` |
| `source` | string | Filter by source: `discord`, `telegram`, `reddit`, etc. |
| `q` | string | Full-text search across title, gist, URL, notes |
| `page` | number | Page number (default: 1) |
| `include_warm` | boolean | Include warm archive items (default: false) |

**Response:**
```json
{
  "items": [IndexItem, ...],
  "total": 42,
  "page": 1,
  "per_page": 30
}
```

---

### `GET /api/items/:id`

Get a single item by ID. Searches hot and warm tiers.

**Response:** `IndexItem` or `404`

---

### `PATCH /api/items/:id`

Update user-editable fields on an item. Writes back to the repo via GitHub API.

**Body (all fields optional):**
```json
{
  "engagement": "done",
  "user_note": "My personal note about this article",
  "highlights": ["interesting quote 1", "key insight 2"]
}
```

**Engagement values:** `none` | `done` | `re-read` | `pinned` | `skip` | `later`

Setting `engagement: "re-read"` automatically resets `age_reset_at` to now.

**Response:** Updated `IndexItem`

---

## Intake

### `POST /api/intake`

Add a URL to the processing queue. Deduplicates by URL.

**Body:**
```json
{
  "url": "https://example.com/article",
  "source": "web",
  "note": "optional note"
}
```

**Response:**
```json
{ "id": "uuid", "queued": true }
```

If already in queue:
```json
{ "id": null, "queued": false, "reason": "Already in queue" }
```

---

## Stats

### `GET /api/stats`

Aggregate statistics across all items.

**Response:**
```json
{
  "total": 150,
  "total_hot": 45,
  "total_warm": 105,
  "total_cold": 0,
  "by_category": { "ai": 20, "hacking": 15, "astrology": 5, "other": 5 },
  "by_engagement": { "none": 30, "done": 8, "pinned": 3, "skip": 2, "re-read": 2, "later": 0 },
  "by_source": { "discord": 25, "reddit": 12, "telegram": 5, "web": 3 },
  "by_priority": { "READ": 18, "SKIM": 12, "SKIP": 8, "HOLD": 5, "EXPIRED": 2 },
  "read_rate": 29,
  "saved_last_30d": 22,
  "saved_by_day": [{ "date": "2026-05-01", "count": 3 }, ...]
}
```

---

## Article fetch

### `GET /api/fetch-article?url=...`

Server-side article extraction using Mozilla Readability. Proxies the fetch to avoid CORS issues.

**Query params:** `url` (required) — the article URL to fetch

**Response:**
```json
{ "html": "<article HTML>", "title": "Article Title" }
```

Returns `{ "html": null, "error": "..." }` on failure.

---

## Error responses

All endpoints return standard error shapes:

```json
{ "error": "Unauthorized" }          // 401
{ "error": "Not found" }             // 404
{ "error": { "fieldErrors": {...} } } // 400 validation error
```

---

## Programmatic usage examples

```bash
# Save a link via curl
curl -X POST https://your-app.vercel.app/api/intake \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "source": "manual", "note": "interesting"}'

# Get unread AI items
curl "https://your-app.vercel.app/api/items?category=ai&engagement=none" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Mark an item as done
curl -X PATCH "https://your-app.vercel.app/api/items/ITEM_ID" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"engagement": "done"}'
```
