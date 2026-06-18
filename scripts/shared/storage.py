"""
Atomic read/write helpers for every JSON and YAML file in the repo.

All writes go to a temp file then os.replace() — a killed process never
leaves a half-written file.
"""

import json
import os
import tempfile
from typing import Any

import yaml

from scripts.shared import config
from scripts.shared.schemas import (
    CATEGORIES,
    IndexItem,
    LinkObject,
    DecisionLogEntry,
)


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _read_json(path: str, default: Any = None) -> Any:
    if not os.path.exists(path):
        return default if default is not None else []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    dir_ = os.path.dirname(os.path.abspath(path)) or "."
    with tempfile.NamedTemporaryFile(
        "w", dir=dir_, suffix=".tmp", delete=False, encoding="utf-8"
    ) as tmp:
        json.dump(data, tmp, indent=2, ensure_ascii=False)
        tmp_path = tmp.name
    os.replace(tmp_path, path)


# ---------------------------------------------------------------------------
# Queue
# ---------------------------------------------------------------------------

def load_queue() -> list[LinkObject]:
    raw = _read_json(config.PATH_QUEUE_UNPROCESSED, [])
    return [LinkObject.from_dict(d) for d in raw]


def save_queue(items: list[LinkObject]) -> None:
    _write_json(config.PATH_QUEUE_UNPROCESSED, [i.to_dict() for i in items])


def load_state() -> dict:
    return _read_json(config.PATH_QUEUE_STATE, {
        "last_inbox_message_id": None,
        "last_prefs_update": None,
        "last_digest_at": None,
    })


def save_state(state: dict) -> None:
    _write_json(config.PATH_QUEUE_STATE, state)


# ---------------------------------------------------------------------------
# Hot index
# ---------------------------------------------------------------------------

def load_index(category: str) -> list[IndexItem]:
    raw = _read_json(config.index_path(category), [])
    return [IndexItem.from_dict(d) for d in raw]


def save_index(category: str, items: list[IndexItem]) -> None:
    _write_json(config.index_path(category), [i.to_dict() for i in items])


def load_all_hot() -> list[IndexItem]:
    items = []
    for cat in CATEGORIES:
        items.extend(load_index(cat))
    return items


def save_all_hot(items: list[IndexItem]) -> None:
    by_cat: dict[str, list[IndexItem]] = {c: [] for c in CATEGORIES}
    for item in items:
        cat = item.primary_category if item.primary_category in CATEGORIES else "other"
        by_cat[cat].append(item)
    for cat, cat_items in by_cat.items():
        save_index(cat, cat_items)


# ---------------------------------------------------------------------------
# Warm archive
# ---------------------------------------------------------------------------

def load_warm(category: str) -> list[IndexItem]:
    raw = _read_json(config.warm_path(category), [])
    return [IndexItem.from_dict(d) for d in raw]


def save_warm(category: str, items: list[IndexItem]) -> None:
    _write_json(config.warm_path(category), [i.to_dict() for i in items])


# ---------------------------------------------------------------------------
# Cold archive (monthly blobs)
# ---------------------------------------------------------------------------

def load_cold(year_month: str) -> list[IndexItem]:
    raw = _read_json(config.cold_path(year_month), [])
    return [IndexItem.from_dict(d) for d in raw]


def append_cold(year_month: str, new_items: list[IndexItem]) -> None:
    existing = load_cold(year_month)
    existing.extend(new_items)
    _write_json(config.cold_path(year_month), [i.to_dict() for i in existing])


# ---------------------------------------------------------------------------
# Audit log (append-only JSONL)
# ---------------------------------------------------------------------------

def append_decision_log(entry: DecisionLogEntry) -> None:
    os.makedirs(os.path.dirname(config.PATH_AUDIT_LOG) or ".", exist_ok=True)
    with open(config.PATH_AUDIT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")


def load_decision_log() -> list[DecisionLogEntry]:
    if not os.path.exists(config.PATH_AUDIT_LOG):
        return []
    entries = []
    with open(config.PATH_AUDIT_LOG, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(DecisionLogEntry.from_dict(json.loads(line)))
                except (json.JSONDecodeError, KeyError):
                    pass  # corrupt line — skip, never crash
    return entries


# ---------------------------------------------------------------------------
# User preferences
# ---------------------------------------------------------------------------

def load_user_prefs() -> dict:
    if not os.path.exists(config.PATH_USER_PREFS):
        return {}
    with open(config.PATH_USER_PREFS, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_user_prefs(prefs: dict) -> None:
    os.makedirs(os.path.dirname(config.PATH_USER_PREFS) or ".", exist_ok=True)
    dir_ = os.path.dirname(os.path.abspath(config.PATH_USER_PREFS)) or "."
    with tempfile.NamedTemporaryFile(
        "w", dir=dir_, suffix=".tmp", delete=False, encoding="utf-8"
    ) as tmp:
        yaml.dump(prefs, tmp, default_flow_style=False, allow_unicode=True)
        tmp_path = tmp.name
    os.replace(tmp_path, config.PATH_USER_PREFS)
