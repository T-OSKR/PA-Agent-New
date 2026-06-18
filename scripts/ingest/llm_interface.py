"""
Abstract base class for LLM analysis.

To wire in a real LLM:
  1. Create scripts/ingest/llm_<provider>.py
  2. Subclass LLMClient and implement analyze_item()
  3. Change the one import line in run_ingest.py

See docs/llm-integration.md for the full contract and prompt structure.
"""

from abc import ABC, abstractmethod

from scripts.shared.schemas import FetchResult, LLMAnalysisResult


class LLMClient(ABC):
    @abstractmethod
    def analyze_item(
        self,
        fetch_result: FetchResult,
        note: str | None,
        existing_index: list[dict],
        user_prefs: dict,
    ) -> LLMAnalysisResult:
        """
        Analyse a fetched item and return structured metadata.

        Args:
            fetch_result:   The fetched content (may be partial/empty on failure).
            note:           Optional freeform note the user added in #inbox.
            existing_index: Up to 50 recent same-category items for redundancy context.
            user_prefs:     Loaded user_prefs.yaml dict for priority/routing bias.

        Returns:
            LLMAnalysisResult with all fields populated.

        Contract:
            - MUST NOT hallucinate on partial content.
              If fetch_result.content_type in ('video_no_transcript', 'paywalled',
              'fetch_failed'), set is_partial=True and base gist on title only.
            - category_confidence values must sum to ≤ 400 (each 0-100).
            - priority must be one of: READ, SKIM, SKIP, HOLD, EXPIRED.
            - redundancy_score is 0-100 (0 = unique, 100 = exact duplicate).
        """
        ...
