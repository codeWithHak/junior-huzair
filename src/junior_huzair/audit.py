"""Audit logging for Junior Huzair.

Writes JSONL (one JSON object per line) to vault/Logs/YYYY-MM-DD.jsonl.
Every action the system takes MUST be logged via log_action().
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import LOGS_PATH

logger = logging.getLogger(__name__)


def log_action(
    action_type: str,
    actor: str = "junior_huzair",
    target: str = "",
    parameters: dict[str, Any] | None = None,
    result: str = "success",
    approval_status: str = "not_required",
) -> dict[str, Any]:
    """Log an action to the daily JSONL audit file.

    Args:
        action_type: What happened (e.g., "file_moved", "email_drafted", "skill_invoked")
        actor: Who did it (e.g., "junior_huzair", "human", "orchestrator", "fs_watcher")
        target: What was acted on (e.g., file path, email address)
        parameters: Additional context (e.g., {"from_folder": "Needs_Action", "to_folder": "Done"})
        result: Outcome (e.g., "success", "error", "dry_run", "skipped")
        approval_status: Approval state (e.g., "not_required", "pending", "approved", "rejected")

    Returns:
        The log entry dict that was written.
    """
    now = datetime.now(timezone.utc)
    log_file = LOGS_PATH / f"{now.strftime('%Y-%m-%d')}.jsonl"

    entry = {
        "timestamp": now.isoformat(),
        "action_type": action_type,
        "actor": actor,
        "target": target,
        "parameters": parameters or {},
        "result": result,
        "approval_status": approval_status,
    }

    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
    except Exception as e:
        logger.error(f"Failed to write audit log: {e}")

    return entry


def read_today_logs() -> list[dict[str, Any]]:
    """Read all log entries from today's log file."""
    now = datetime.now(timezone.utc)
    log_file = LOGS_PATH / f"{now.strftime('%Y-%m-%d')}.jsonl"

    if not log_file.exists():
        return []

    entries = []
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    logger.warning(f"Skipping malformed log line: {line[:80]}")
    return entries


def read_logs_for_date(date_str: str) -> list[dict[str, Any]]:
    """Read all log entries for a specific date (YYYY-MM-DD format)."""
    log_file = LOGS_PATH / f"{date_str}.jsonl"
    if not log_file.exists():
        return []

    entries = []
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    logger.warning(f"Skipping malformed log line: {line[:80]}")
    return entries
