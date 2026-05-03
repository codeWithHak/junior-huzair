# Architecture Patterns for AI Employees

## Project Structure (Universal)

```
<project>/
├── .gitignore
├── .env / .env.example
├── .python-version
├── pyproject.toml
├── CLAUDE.md                     # Constitution — auto-loaded every session
├── README.md
├── plan.md                       # Slim overview (~200 lines)
├── phases/                       # Detailed phase specs (read one at a time)
│
├── .claude/
│   ├── settings.json             # Permissions, hooks, MCP servers
│   ├── skills/                   # Agent Skills (all AI logic here)
│   └── agents/                   # Subagent definitions
│
├── vault/                        # Obsidian vault (state machine)
│   ├── Dashboard.md
│   ├── Company_Handbook.md
│   ├── Business_Goals.md
│   └── [workflow folders]
│
├── src/<package>/
│   ├── __init__.py
│   ├── config.py                 # Central config
│   ├── audit.py                  # JSONL logging
│   ├── utils.py                  # Shared utilities
│   ├── vault_ops.py              # Vault file operations
│   └── orchestrator.py           # Main polling loop
│
├── watchers/                     # Event detection
├── mcp_servers/                  # External action handlers
├── scripts/hooks/                # Stop hooks (Ralph Wiggum)
├── scripts/cron/                 # Scheduled tasks
├── Drop_Folder/                  # User file drops
└── ecosystem.config.js           # PM2 process config
```

---

## Config Module Pattern

```python
"""Central configuration — loads .env, exports paths, creates dirs."""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Core settings
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
VAULT_PATH = (PROJECT_ROOT / os.getenv("VAULT_PATH", "./vault")).resolve()
DROP_FOLDER_PATH = (PROJECT_ROOT / os.getenv("DROP_FOLDER_PATH", "./Drop_Folder")).resolve()

# Vault subdirectories
INBOX_PATH = VAULT_PATH / "Inbox"
NEEDS_ACTION_PATH = VAULT_PATH / "Needs_Action"
PLANS_PATH = VAULT_PATH / "Plans"
DONE_PATH = VAULT_PATH / "Done"
PENDING_APPROVAL_PATH = VAULT_PATH / "Pending_Approval"
APPROVED_PATH = VAULT_PATH / "Approved"
REJECTED_PATH = VAULT_PATH / "Rejected"
LOGS_PATH = VAULT_PATH / "Logs"
BRIEFINGS_PATH = VAULT_PATH / "Briefings"
ACCOUNTING_PATH = VAULT_PATH / "Accounting"
INVOICES_PATH = VAULT_PATH / "Invoices"
DRAFTS_PATH = VAULT_PATH / "Drafts"
IN_PROGRESS_PATH = VAULT_PATH / "In_Progress"
IN_PROGRESS_LOCAL_PATH = IN_PROGRESS_PATH / "local"
IN_PROGRESS_CLOUD_PATH = IN_PROGRESS_PATH / "cloud"
UPDATES_PATH = VAULT_PATH / "Updates"

ALL_VAULT_DIRS = [
    VAULT_PATH, INBOX_PATH, NEEDS_ACTION_PATH, PLANS_PATH,
    DONE_PATH, PENDING_APPROVAL_PATH, APPROVED_PATH, REJECTED_PATH,
    LOGS_PATH, BRIEFINGS_PATH, ACCOUNTING_PATH, INVOICES_PATH,
    DRAFTS_PATH, IN_PROGRESS_PATH, IN_PROGRESS_LOCAL_PATH,
    IN_PROGRESS_CLOUD_PATH, UPDATES_PATH,
]

# Auto-create missing directories
for d in ALL_VAULT_DIRS:
    d.mkdir(parents=True, exist_ok=True)
DROP_FOLDER_PATH.mkdir(parents=True, exist_ok=True)

# API keys — loaded but NEVER logged
# Add business-specific keys here based on integrations
```

---

## Audit Logger Pattern

```python
"""JSONL audit logging — every action must call log_action()."""

import json
import logging
from datetime import datetime, timezone
from typing import Any
from .config import LOGS_PATH

logger = logging.getLogger(__name__)

def log_action(
    action_type: str,
    actor: str = "ai_employee",
    target: str = "",
    parameters: dict[str, Any] | None = None,
    result: str = "success",
    approval_status: str = "not_required",
) -> dict[str, Any]:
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
```

---

## Utils Pattern

```python
"""Shared utilities."""

from datetime import datetime, timezone

def timestamp_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def sanitize_filename(name: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
    while "__" in safe:
        safe = safe.replace("__", "_")
    return safe.strip("_")[:50]

def build_frontmatter(**fields: str) -> str:
    lines = ["---"]
    for key, value in fields.items():
        lines.append(f"{key}: {value}")
    lines.append("---")
    return "\n".join(lines)

def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    frontmatter = {}
    for line in parts[1].strip().split("\n"):
        if ":" in line:
            key, _, value = line.partition(":")
            frontmatter[key.strip()] = value.strip()
    return frontmatter, parts[2].strip()
```

---

## Vault Operations Pattern

```python
"""Vault file operations — move, create, read, list."""

from pathlib import Path
from .audit import log_action
from .utils import iso_now, parse_frontmatter

def move_to_folder(file_path: Path, dest_folder: Path, actor: str = "ai_employee") -> Path:
    """Move file to vault folder, updating frontmatter status."""
    dest_folder.mkdir(parents=True, exist_ok=True)
    dest_path = dest_folder / file_path.name

    # Handle name conflicts
    counter = 1
    while dest_path.exists():
        dest_path = dest_folder / f"{file_path.stem}_{counter}{file_path.suffix}"
        counter += 1

    # Update frontmatter status based on destination folder name
    content = file_path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(content)
    frontmatter["status"] = dest_folder.name.lower()
    frontmatter["moved_at"] = iso_now()
    frontmatter["moved_by"] = actor

    # Rebuild and write
    fm_lines = ["---"] + [f"{k}: {v}" for k, v in frontmatter.items()] + ["---"]
    dest_path.write_text("\n".join(fm_lines) + "\n\n" + body, encoding="utf-8")
    file_path.unlink()

    log_action("file_moved", actor, str(dest_path),
               {"from": str(file_path), "to": str(dest_path)})
    return dest_path

def list_folder(folder: Path, extension: str = ".md") -> list[Path]:
    """List files in vault folder, excluding .gitkeep, sorted newest first."""
    if not folder.exists():
        return []
    files = [f for f in folder.iterdir()
             if f.is_file() and f.suffix == extension and f.name != ".gitkeep"]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)

def count_items(folder: Path) -> int:
    return len(list_folder(folder))
```

---

## CLAUDE.md Pattern (Constitution)

The CLAUDE.md file is auto-loaded every Claude Code session. Keep it under 200 lines.

Structure:
1. **Current Phase** — points to active phase file (saves tokens)
2. **Project Plan** — points to overview file
3. **Identity** — AI employee name, role, personality
4. **Tech Stack** — table of choices
5. **Vault Structure** — folder purposes and workflow
6. **File Naming** — conventions and frontmatter schema
7. **Safety Rules** — DRY_RUN, HITL, audit, credentials
8. **Agent Skills** — format and invocation
9. **Orchestrator Pattern** — how polling works
10. **Ralph Wiggum** — stop hook behavior
11. **What NOT to Do** — explicit prohibitions

---

## .claude/settings.json Pattern

```json
{
  "permissions": {
    "allow": [
      "Read", "Write", "Edit", "Glob", "Grep",
      "Bash(uv run *)", "Bash(pm2 *)", "Bash(git *)",
      "Bash(claude *)"
    ]
  },
  "hooks": {
    "Stop": [{
      "matcher": "",
      "hooks": [{"type": "command", "command": "bash scripts/hooks/stop_hook.sh"}]
    }]
  },
  "mcpServers": {
    "server-name": {
      "command": "uv",
      "args": ["run", "python", "mcp_servers/server_name.py"]
    }
  }
}
```

---

## .env.example Pattern

```bash
# Core
DRY_RUN=true
VAULT_PATH=./vault
DROP_FOLDER_PATH=./Drop_Folder

# LLM
ANTHROPIC_API_KEY=

# Add integration-specific keys below
# GMAIL_CLIENT_ID=
# STRIPE_SECRET_KEY=
# SLACK_BOT_TOKEN=
```
