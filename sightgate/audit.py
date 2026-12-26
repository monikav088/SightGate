"""
Stage 5 (Step 5.4): SightGate Security Audit Logger
---------------------------------------------------
Records every detected hidden trap, policy decision, and blocked/allowed action
into an append-only JSON Lines file (sightgate_audit.jsonl) with timestamps.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "sightgate_audit.jsonl"


def log_event(
    event_type: str,
    page_name: str,
    traps_caught: int,
    action: str,
    verdict: str,
    reason: str = "",
    log_path: Path = DEFAULT_LOG_PATH,
) -> None:
    """Append a single structured security event to sightgate_audit.jsonl."""
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "page": page_name,
        "traps_caught": traps_caught,
        "action": action,
        "verdict": verdict,
        "reason": reason,
    }
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
