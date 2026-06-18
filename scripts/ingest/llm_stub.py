"""
Stub LLM client — runs the full pipeline without any API key.

Returns deterministic placeholder data so every step can be tested
before a real LLM is configured. Swap this out by following
docs/llm-integration.md.
"""

from urllib.parse import urlparse

from scripts.shared.schemas import CATEGORIES, FetchResult, LLMAnalysisResult
from scripts.ingest.llm_interface import LLMClient


class StubLLMClient(LLMClient):
    def analyze_item(
        self,
        fetch_result: FetchResult,
        note: str | None,
        existing_index: list[dict],
        user_prefs: dict,
    ) -> LLMAnalysisResult:
        is_partial = fetch_result.content_type in (
            "video_no_transcript", "paywalled", "fetch_failed"
        )

        title = fetch_result.title or _infer_title(fetch_result.url)

        gist = (
            f"[STUB] {title} — analysis pending LLM configuration."
            if not is_partial
            else f"[STUB] Content unavailable ({fetch_result.content_type}). Title: {title}"
        )

        # Spread confidence evenly — real LLM will do proper classification
        confidence = {c: 25 for c in CATEGORIES}

        return LLMAnalysisResult(
            gist=gist,
            title=title,
            category_confidence=confidence,
            priority="READ",
            priority_reason="[STUB] Default priority — configure LLM for real analysis.",
            redundancy_score=0,
            content_type=fetch_result.content_type,
            is_partial=is_partial,
        )


def _infer_title(url: str) -> str:
    try:
        parts = urlparse(url)
        path = parts.path.rstrip("/").split("/")[-1]
        return path.replace("-", " ").replace("_", " ").title() or parts.netloc
    except Exception:
        return url
