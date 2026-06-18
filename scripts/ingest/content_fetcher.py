"""
Fetches content from a URL and returns a FetchResult.

Handles three content types:
  - YouTube videos  → transcript via youtube-transcript-api
  - Articles        → full text via trafilatura
  - Paywalled/dead  → graceful failure with descriptive content_type

Never raises — all errors are captured in FetchResult.fetch_error.
"""

import re
from urllib.parse import urlparse

import requests
import trafilatura

from scripts.shared.schemas import FetchResult

# YouTube URL patterns
_YT_RE = re.compile(
    r"(youtube\.com/watch\?.*v=|youtu\.be/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})"
)

# Domains known to be paywalled — best-effort heuristic
_PAYWALL_DOMAINS = {
    "nytimes.com", "wsj.com", "ft.com", "bloomberg.com",
    "economist.com", "thetimes.co.uk", "washingtonpost.com",
    "theathletic.com", "medium.com",  # medium is soft-paywalled
}

# Minimum characters of extracted text before we consider it a paywall block
_MIN_CONTENT_LENGTH = 200


def _extract_video_id(url: str) -> str | None:
    m = _YT_RE.search(url)
    return m.group(2) if m else None


def _is_youtube(url: str) -> bool:
    return bool(_YT_RE.search(url))


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lstrip("www.")
    except Exception:
        return ""


def _fetch_youtube(url: str) -> FetchResult:
    from youtube_transcript_api import (
        YouTubeTranscriptApi,
        TranscriptsDisabled,
        NoTranscriptFound,
        VideoUnavailable,
    )

    video_id = _extract_video_id(url)
    if not video_id:
        return FetchResult(url=url, content_type="fetch_failed", fetch_error="Could not parse YouTube video ID.")

    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        text = " ".join(entry["text"] for entry in transcript_list)
        # Fetch title via oEmbed (no API key needed)
        title = _fetch_yt_title(url)
        return FetchResult(url=url, content_type="video", raw_text=text, title=title)

    except (TranscriptsDisabled, NoTranscriptFound):
        title = _fetch_yt_title(url)
        return FetchResult(
            url=url,
            content_type="video_no_transcript",
            title=title,
            fetch_error="No captions or transcript available for this video.",
        )
    except VideoUnavailable:
        return FetchResult(
            url=url,
            content_type="fetch_failed",
            fetch_error="YouTube video is unavailable (deleted or private).",
        )
    except Exception as e:
        return FetchResult(url=url, content_type="fetch_failed", fetch_error=str(e))


def _fetch_yt_title(url: str) -> str:
    """Best-effort title fetch via YouTube oEmbed — no API key required."""
    try:
        resp = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": url, "format": "json"},
            timeout=10,
        )
        if resp.ok:
            return resp.json().get("title", "")
    except Exception:
        pass
    return ""


def _fetch_article(url: str) -> FetchResult:
    domain = _domain(url)

    # Known paywall — attempt fetch but expect failure
    is_known_paywall = any(pw in domain for pw in _PAYWALL_DOMAINS)

    try:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            if is_known_paywall:
                return FetchResult(url=url, content_type="paywalled", fetch_error="Paywall detected — no content extracted.")
            return FetchResult(url=url, content_type="fetch_failed", fetch_error="trafilatura returned empty response.")

        text = trafilatura.extract(
            downloaded,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
        )
        title = trafilatura.extract_metadata(downloaded)
        title_str = title.title if title and title.title else ""

        if not text or len(text) < _MIN_CONTENT_LENGTH:
            if is_known_paywall:
                return FetchResult(url=url, content_type="paywalled", title=title_str, fetch_error="Paywall detected — content too short to be real.")
            # Short content but not a known paywall — return what we have
            return FetchResult(url=url, content_type="article", raw_text=text or "", title=title_str)

        return FetchResult(url=url, content_type="article", raw_text=text, title=title_str)

    except Exception as e:
        return FetchResult(url=url, content_type="fetch_failed", fetch_error=str(e))


def fetch(url: str) -> FetchResult:
    """
    Main entry point. Detects URL type and dispatches to the right fetcher.
    Always returns a FetchResult — never raises.
    """
    if _is_youtube(url):
        return _fetch_youtube(url)
    return _fetch_article(url)
