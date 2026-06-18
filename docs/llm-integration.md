# LLM Integration

The system ships with a stub LLM that runs the full pipeline without any API key. When you're ready to wire in a real LLM, follow this guide.

---

## The interface

All LLM clients implement one abstract method in `scripts/ingest/llm_interface.py`:

```python
def analyze_item(
    self,
    fetch_result: FetchResult,
    note: str | None,
    existing_index: list[dict],
    user_prefs: dict,
) -> LLMAnalysisResult:
```

### Inputs

**`fetch_result`** — the fetched content:
```python
@dataclass
class FetchResult:
    url: str
    content_type: str   # "article" | "video" | "video_no_transcript" | "paywalled" | "fetch_failed" | "unknown"
    raw_text: str       # full extracted text (empty if unavailable)
    title: str          # page/video title (may be empty)
    fetch_error: str    # error message if fetch failed
```

**`note`** — freeform text the user added after the URL in #inbox (may be None).

**`existing_index`** — list of up to 50 recent same-category IndexItem dicts for redundancy checking.

**`user_prefs`** — loaded `audit/user_prefs.yaml` as a dict for priority/routing bias.

### Output

```python
@dataclass
class LLMAnalysisResult:
    gist: str               # 2-3 sentence plain English summary
    title: str              # page title (use fetch_result.title if available)
    category_confidence: dict  # {"ai": 81, "hacking": 34, "astrology": 0, "other": 10}
    priority: str           # READ | SKIM | SKIP | HOLD | EXPIRED
    priority_reason: str    # one sentence explaining the priority
    redundancy_score: int   # 0-100 (0=unique, 100=exact duplicate)
    content_type: str       # pass through from fetch_result
    is_partial: bool        # True when content was unavailable
```

### Contract

- **Never hallucinate on partial content.** If `fetch_result.content_type` is `video_no_transcript`, `paywalled`, or `fetch_failed`, set `is_partial=True` and base the gist on the title only.
- `category_confidence` values are each 0–100. They don't need to sum to 100.
- `priority` must be exactly one of: `READ`, `SKIM`, `SKIP`, `HOLD`, `EXPIRED`.
- `redundancy_score` is 0–100. Compare against `existing_index` to determine similarity.

---

## Prompt structure

Here is the recommended prompt structure. Adapt it to your provider's format.

```
You are a personal knowledge librarian. Analyze the following content and return structured JSON.

## Content
URL: {url}
Title: {title}
Content type: {content_type}
{raw_text if available, else "Content unavailable — base analysis on title only."}

## User note
{note if present, else "None"}

## Existing items in this category (for redundancy check)
{JSON list of existing_index items, truncated to 50}

## User preferences
{user_prefs YAML as text}

## Instructions
1. Write a 2-3 sentence plain English gist. If content is unavailable, base it on the title only and set is_partial=true.
2. Assign confidence scores (0-100) for each category: ai, hacking, astrology, other.
3. Assign a priority: READ (unique, fresh), SKIM (useful but overlaps), SKIP (redundant/outdated), HOLD (good but queue heavy), EXPIRED (time-sensitive, >5 days old).
4. Write a one-sentence priority_reason.
5. Assign a redundancy_score (0-100) based on similarity to existing items.
6. Do NOT hallucinate content that was not in the fetched text.

Return ONLY valid JSON matching this schema:
{
  "gist": "...",
  "title": "...",
  "category_confidence": {"ai": 0, "hacking": 0, "astrology": 0, "other": 0},
  "priority": "READ",
  "priority_reason": "...",
  "redundancy_score": 0,
  "content_type": "...",
  "is_partial": false
}
```

---

## Swapping in your LLM

### Step 1 — Create your client file

Create `scripts/ingest/llm_<provider>.py`. Example for any OpenAI-compatible API:

```python
import json
import requests
from scripts.shared import config
from scripts.shared.schemas import FetchResult, LLMAnalysisResult, CATEGORIES
from scripts.ingest.llm_interface import LLMClient


class OpenAILLMClient(LLMClient):
    def analyze_item(self, fetch_result, note, existing_index, user_prefs):
        prompt = _build_prompt(fetch_result, note, existing_index, user_prefs)

        resp = requests.post(
            f"{config.LLM_API_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
            json={
                "model": config.LLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "temperature": 0.2,
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = json.loads(resp.json()["choices"][0]["message"]["content"])

        return LLMAnalysisResult(
            gist=data["gist"],
            title=data.get("title") or fetch_result.title,
            category_confidence=data["category_confidence"],
            priority=data["priority"],
            priority_reason=data["priority_reason"],
            redundancy_score=int(data.get("redundancy_score", 0)),
            content_type=data.get("content_type", fetch_result.content_type),
            is_partial=data.get("is_partial", False),
        )


def _build_prompt(fetch_result, note, existing_index, user_prefs):
    import yaml
    content = fetch_result.raw_text[:8000] if fetch_result.raw_text else "Content unavailable."
    index_str = json.dumps(existing_index[:10], indent=2)  # keep prompt short
    prefs_str = yaml.dump(user_prefs, default_flow_style=False)

    return f"""You are a personal knowledge librarian. Analyze the content and return JSON.

URL: {fetch_result.url}
Title: {fetch_result.title}
Content type: {fetch_result.content_type}

Content:
{content}

User note: {note or 'None'}

Recent items in this category (for redundancy):
{index_str}

User preferences:
{prefs_str}

Return JSON with keys: gist, title, category_confidence (ai/hacking/astrology/other, 0-100 each),
priority (READ/SKIM/SKIP/HOLD/EXPIRED), priority_reason, redundancy_score (0-100),
content_type, is_partial (bool).
Do not hallucinate content that was not in the text."""
```

### Step 2 — Change one import line in `run_ingest.py`

```python
# Before (stub):
from scripts.ingest.llm_stub import StubLLMClient as LLMClientClass

# After (your provider):
from scripts.ingest.llm_openai import OpenAILLMClient as LLMClientClass
```

That's it. No other changes needed.

---

## Testing your client

Trigger a manual ingest run from Actions → Ingest → Run workflow. Check the workflow logs for `[ingest]` lines. If the LLM call fails, the item is marked as `fetch_failed` and routed to #failed — the pipeline never crashes on a single bad item.
