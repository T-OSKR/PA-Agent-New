"""
Polls Reddit for new links from configured subreddits and/or saved posts.
Produces LinkObject(source="reddit") entries, appends to queue.

Config: audit/reddit_config.yaml
State:  queue/reddit_state.json

Setup:
  1. Create a Reddit app at reddit.com/prefs/apps (script type)
  2. Set REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD
  3. Edit audit/reddit_config.yaml to add subreddits or enable saved_posts
"""

import json
import os
import tempfile
from datetime import datetime, timezone

import praw
import yaml

from scripts.shared import config, storage
from scripts.shared.schemas import LinkObject


def _load_reddit_config() -> dict:
    if not os.path.exists(config.PATH_REDDIT_CONFIG):
        return {"saved_posts": False, "subreddits": []}
    with open(config.PATH_REDDIT_CONFIG, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_state() -> dict:
    if os.path.exists(config.PATH_REDDIT_STATE):
        with open(config.PATH_REDDIT_STATE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"seen_fullnames": [], "last_saved_post_id": None}


def _save_state(state: dict) -> None:
    os.makedirs("queue", exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir="queue", suffix=".tmp", delete=False, encoding="utf-8") as tmp:
        json.dump(state, tmp)
        tmp_path = tmp.name
    os.replace(tmp_path, config.PATH_REDDIT_STATE)


def _make_reddit() -> praw.Reddit:
    return praw.Reddit(
        client_id=config.REDDIT_CLIENT_ID,
        client_secret=config.REDDIT_CLIENT_SECRET,
        username=config.REDDIT_USERNAME,
        password=config.REDDIT_PASSWORD,
        user_agent=config.REDDIT_USER_AGENT,
    )


def _post_to_link(post) -> str:
    """Return the best URL for a Reddit post — linked URL for link posts, permalink for self posts."""
    if post.is_self:
        return f"https://reddit.com{post.permalink}"
    return post.url


def poll_reddit() -> list[LinkObject]:
    if not config.REDDIT_CLIENT_ID:
        print("[reddit_poller] REDDIT_CLIENT_ID not set — skipping.")
        return []

    reddit_cfg = _load_reddit_config()
    if not reddit_cfg.get("subreddits") and not reddit_cfg.get("saved_posts"):
        print("[reddit_poller] No subreddits or saved_posts configured — skipping.")
        return []

    state = _load_state()
    seen: set = set(state.get("seen_fullnames", []))
    new_links: list[LinkObject] = []

    try:
        reddit = _make_reddit()

        # ── Subreddit polling ─────────────────────────────────────────────────
        for sub_cfg in reddit_cfg.get("subreddits", []):
            name  = sub_cfg.get("name", "")
            mode  = sub_cfg.get("mode", "hot")
            limit = sub_cfg.get("limit", 25)

            if not name:
                continue

            try:
                subreddit = reddit.subreddit(name)
                listing = getattr(subreddit, mode)(limit=limit)

                for post in listing:
                    if post.fullname in seen:
                        continue
                    seen.add(post.fullname)

                    url = _post_to_link(post)
                    note = f"r/{name} — {post.title}"

                    new_links.append(LinkObject(
                        url=url,
                        source="reddit",
                        note=note,
                        saved_at=datetime.now(timezone.utc).isoformat(),
                    ))
                    print(f"[reddit_poller] Found: {url}")

            except Exception as e:
                print(f"[reddit_poller] ERROR polling r/{name}: {e}")

        # ── Saved posts ───────────────────────────────────────────────────────
        if reddit_cfg.get("saved_posts"):
            try:
                me = reddit.user.me()
                for post in me.saved(limit=100):
                    if not hasattr(post, "url"):
                        continue  # skip saved comments
                    if post.fullname in seen:
                        continue
                    seen.add(post.fullname)

                    url = _post_to_link(post)
                    note = f"Reddit saved — {post.title}"

                    new_links.append(LinkObject(
                        url=url,
                        source="reddit",
                        note=note,
                        saved_at=datetime.now(timezone.utc).isoformat(),
                    ))
                    print(f"[reddit_poller] Saved post: {url}")

            except Exception as e:
                print(f"[reddit_poller] ERROR fetching saved posts: {e}")

    except Exception as e:
        print(f"[reddit_poller] ERROR connecting to Reddit: {e}")
        return []

    # Persist seen fullnames (cap at 5000 to avoid unbounded growth)
    state["seen_fullnames"] = list(seen)[-5000:]
    _save_state(state)

    print(f"[reddit_poller] {len(new_links)} new link(s) from Reddit.")
    return new_links
