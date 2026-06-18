"""
Appends DecisionLogEntry objects to audit/decisions.log (JSONL).
"""

from scripts.shared import storage
from scripts.shared.schemas import DecisionLogEntry


def log_decisions(decisions: list[DecisionLogEntry]) -> None:
    for entry in decisions:
        storage.append_decision_log(entry)
    if decisions:
        print(f"[audit_logger] Wrote {len(decisions)} decision(s) to decisions.log")
