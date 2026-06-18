"""
Monitors YouTube channels and playlists for new videos.
Produces LinkObject(source="youtube") entries, appends to queue.

Uses YouTube Data API v3 (free tier: 10,000 units/day).
Checking 10 channels costs ~100 units — well within limits.

Config: audit/youtube_subscriptions.yaml
State:  queue/youtube_state.json

Setup:
  1. Create a project at console.cloud.google.com
  2. Enable YouTube Data API v3
  3. Create an API key (no OAuth needed — public data only)
  4. Set YOUTUBE_API_KEY secret
  5. Edit audit/youtube_subscriptions.yaml to add channels/playlists
"""

import json
import os
import tempfile
from datetime import datetime, timezone

import yaml
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from scripts.shared import config
from scripts.shared.schemas import LinkObject


def _load_yt_config() -> dict:
    if not os.path.exists(config.PATH_YOUTUBE_CONFIG):
        return {"channels": [], "playlists": []}
    with open(config.PATH_YOUTUBE_CONFIG, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_state() -> dict:
    if os.path.exists(config.PATH_YOUTUBE_STATE):
        with open(config.PATH_YOUTUBE_STATE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_state(state: dict) -> None:
    os.makedirs("queue", exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir="queue", suffix=".tmp", delete=False, encoding="utf-8") as tmp:
        json.dump(state, tmp)
        tmp_path = tmp.name
    os.replace(tmp_path, config.PATH_YOUTUBE_STATE)


def _channel_uploads_playlist(youtube, channel_id: str) -> str | None:
    """Get the uploads playlist ID for a channel (cheaper than search.list)."""
    try:
        resp = youtube.channels().list(part="contentDetails", id=channel_id).execute()
        items = resp.get("items", [])
        if not items:
            return None
        return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    except HttpError as e:
        print(f"[youtube_monitor] ERROR getting uploads playlist for {channel_id}: {e}")
        return None


def _get_playlist_videos(youtube, playlist_id: str, max_results: int = 10) -> list[dict]:
    """Return recent videos from a playlist."""
    try:
        resp = youtube.playlistItems().list(
            part="snippet",
            playlistId=playlist_id,
            maxResults=max_results,
        ).execute()
        return resp.get("items", [])
    except HttpError as e:
        print(f"[youtube_monitor] ERROR fetching playlist {playlist_id}: {e}")
        return []


def poll_youtube() -> list[LinkObject]:
    if not config.YOUTUBE_API_KEY:
        print("[youtube_monitor] YOUTUBE_API_KEY not set — skipping.")
        return []

    yt_cfg = _load_yt_config()
    if not yt_cfg.get("channels") and not yt_cfg.get("playlists"):
        print("[youtube_monitor] No channels or playlists configured — skipping.")
        return []

    state = _load_state()
    new_links: list[LinkObject] = []

    try:
        youtube = build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)

        # ── Channel monitoring ────────────────────────────────────────────────
        for ch in yt_cfg.get("channels", []):
            ch_id   = ch.get("id", "")
            ch_name = ch.get("name", ch_id)
            if not ch_id:
                continue

            uploads_playlist = _channel_uploads_playlist(youtube, ch_id)
            if not uploads_playlist:
                continue

            videos = _get_playlist_videos(youtube, uploads_playlist, max_results=5)
            last_seen = state.get(f"channel_{ch_id}")

            for video in videos:
                snippet  = video.get("snippet", {})
                video_id = snippet.get("resourceId", {}).get("videoId")
                title    = snippet.get("title", "")

                if not video_id:
                    continue
                if video_id == last_seen:
                    break  # reached already-seen videos

                url = f"https://www.youtube.com/watch?v={video_id}"
                new_links.append(LinkObject(
                    url=url,
                    source="youtube",
                    note=f"{ch_name} — {title}",
                    saved_at=datetime.now(timezone.utc).isoformat(),
                ))
                print(f"[youtube_monitor] New video from {ch_name}: {url}")

            # Update state with the most recent video ID
            if videos:
                first_snippet = videos[0].get("snippet", {})
                first_id = first_snippet.get("resourceId", {}).get("videoId")
                if first_id:
                    state[f"channel_{ch_id}"] = first_id

        # ── Playlist monitoring ───────────────────────────────────────────────
        for pl in yt_cfg.get("playlists", []):
            pl_id   = pl.get("id", "")
            pl_name = pl.get("name", pl_id)
            if not pl_id:
                continue

            videos = _get_playlist_videos(youtube, pl_id, max_results=10)
            last_seen = state.get(f"playlist_{pl_id}")

            for video in videos:
                snippet  = video.get("snippet", {})
                video_id = snippet.get("resourceId", {}).get("videoId")
                title    = snippet.get("title", "")

                if not video_id:
                    continue
                if video_id == last_seen:
                    break

                url = f"https://www.youtube.com/watch?v={video_id}"
                new_links.append(LinkObject(
                    url=url,
                    source="youtube",
                    note=f"Playlist: {pl_name} — {title}",
                    saved_at=datetime.now(timezone.utc).isoformat(),
                ))
                print(f"[youtube_monitor] New video from playlist {pl_name}: {url}")

            if videos:
                first_snippet = videos[0].get("snippet", {})
                first_id = first_snippet.get("resourceId", {}).get("videoId")
                if first_id:
                    state[f"playlist_{pl_id}"] = first_id

    except Exception as e:
        print(f"[youtube_monitor] ERROR: {e}")
        return []

    _save_state(state)
    print(f"[youtube_monitor] {len(new_links)} new video(s) from YouTube.")
    return new_links
