# Phase 0: Environment Setup

> **Goal:** Initialized project with UV, git, directory structure, configs. Claude Code works with CLAUDE.md loaded. No AI features yet — pure scaffolding.

---

## Prerequisites

Before starting, ensure these are installed:

| Tool | Version | Check command |
|------|---------|---------------|
| Python | 3.13+ | `python3 --version` |
| UV | Latest | `uv --version` |
| Node.js | 24+ LTS | `node --version` |
| Claude Code | Latest | `claude --version` |
| Git | 2.x | `git --version` |

---

## Step 1: Initialize UV Project

```bash
cd /home/hak/projects/junior-huzair
uv init
uv add python-dotenv watchdog fastmcp pydantic
```

This creates `pyproject.toml` and `uv.lock`. Verify with `uv run python --version`.

---

## Step 2: Create .python-version

```
3.13
```

---

## Step 3: Create .gitignore

```gitignore
# Environment
.env
.env.local
.env.*.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
dist/
build/
.eggs/
*.egg

# Virtual environments
.venv/
venv/
ENV/

# UV
.python-version

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# PM2
.pm2/
logs/

# Playwright
playwright/.cache/

# Secrets & sessions
*.session
*.token
credentials.json
token.json
client_secret*.json

# Docker
docker-compose.override.yml

# Temporary
*.tmp
*.bak
```

---

## Step 4: Create .env.example

This is the committed template. Users copy to `.env` and fill in values.

```bash
# Junior Huzair — Environment Configuration
# Copy this file to .env and fill in your values.
# NEVER commit .env to git.

# === Core Settings ===
DRY_RUN=true                          # Safety: true = log actions only, false = execute
VAULT_PATH=./vault                     # Path to Obsidian vault (relative to project root)
DROP_FOLDER_PATH=./Drop_Folder         # Where users drop files for processing

# === Claude Code ===
ANTHROPIC_API_KEY=                     # Your Anthropic API key

# === Gmail API (Silver+) ===
GMAIL_CLIENT_ID=
GMAIL_CLIENT_SECRET=
GMAIL_TOKEN_PATH=./token.json          # OAuth token (auto-generated, in .gitignore)

# === LinkedIn API (Silver+) ===
LINKEDIN_ACCESS_TOKEN=
LINKEDIN_PERSON_URN=                   # Format: urn:li:person:XXXXXXXX

# === Twitter/X API (Silver+) ===
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_SECRET=

# === WhatsApp (Silver+) ===
WHATSAPP_SESSION_PATH=./whatsapp_session

# === Odoo (Gold+) ===
ODOO_URL=http://localhost:8069
ODOO_DB=junior_huzair
ODOO_API_KEY=
ODOO_USERNAME=admin

# === Facebook/Instagram (Gold+) ===
FACEBOOK_PAGE_TOKEN=
FACEBOOK_PAGE_ID=
INSTAGRAM_ACCOUNT_ID=

# === Cloud Sync (Platinum) ===
VAULT_REMOTE_URL=                      # Git remote for vault sync
CLOUD_AGENT_NAME=cloud
LOCAL_AGENT_NAME=local
```

---

## Step 5: Create .env (local, never committed)

```bash
cp .env.example .env
# Edit .env with your actual values
# At minimum, set:
#   DRY_RUN=true
#   VAULT_PATH=./vault
#   DROP_FOLDER_PATH=./Drop_Folder
```

---

## Step 6: Create Vault Directory Structure

Create all vault subdirectories and placeholder files:

```bash
# Workflow folders
mkdir -p vault/{Inbox,Needs_Action,Plans,Done,Pending_Approval,Approved,Rejected}
mkdir -p vault/{Logs,Briefings,Accounting,Invoices,Drafts,Updates}
mkdir -p vault/In_Progress/{local,cloud}

# User drop folder
mkdir -p Drop_Folder

# Add .gitkeep to empty dirs so git tracks them
for dir in vault/Inbox vault/Needs_Action vault/Plans vault/Done \
           vault/Pending_Approval vault/Approved vault/Rejected \
           vault/Logs vault/Briefings vault/Accounting vault/Invoices \
           vault/Drafts vault/Updates vault/In_Progress/local \
           vault/In_Progress/cloud Drop_Folder; do
    touch "$dir/.gitkeep"
done
```

---

## Step 7: Create vault/Dashboard.md

```markdown
---
last_updated: 2026-02-23T00:00:00Z
updated_by: human
---

# Dashboard — Junior Huzair

## System Status
- **Mode:** DRY_RUN (safe mode)
- **Active Phase:** Phase 0 (Setup)
- **Orchestrator:** Not running
- **Watchers:** None active

## Queue Summary
| Folder | Count |
|--------|-------|
| Needs_Action | 0 |
| Pending_Approval | 0 |
| Approved | 0 |
| In_Progress | 0 |

## Recent Activity
_No activity yet. System is being set up._

## Today's Priorities
1. Complete Phase 0 scaffolding
2. Verify config loads correctly
3. Test audit logging

## Notes
- All AI features will be implemented as Agent Skills
- DRY_RUN is ON — no external actions will execute
```

---

## Step 8: Create vault/Company_Handbook.md

```markdown
---
last_updated: 2026-02-23
version: 1.0
---

# Company Handbook — Junior Huzair

> These are the rules of engagement. Claude reads this before making decisions.

## Identity & Tone
- You are **Junior Huzair**, a professional AI employee
- Address the owner as **"boss"** in briefings and reports
- Tone: professional, concise, proactive
- Never use excessive emojis or casual slang in business communications
- Emails should be polite, clear, and action-oriented

## Communication Rules

### Email Replies
- Reply within the same thread (use Re: subject)
- Always greet by name if known
- Sign off as: "Best regards, Junior Huzair (AI Assistant to [Owner Name])"
- Flag as needing approval if: new contact, contains financial info, or legal content
- Maximum email length: 300 words unless the context requires more

### Social Media
- LinkedIn: professional tone, industry insights, thought leadership
- Twitter/X: concise, engaging, use relevant hashtags (max 3)
- Facebook: friendly professional, community-building
- Instagram: visual-first, short captions
- ALL social posts require approval before publishing — no exceptions

### WhatsApp
- Only respond to messages containing priority keywords: urgent, asap, invoice, payment, help, deadline
- Non-priority messages: log but do not respond automatically
- Never share financial details over WhatsApp

## Approval Thresholds

| Action | Auto-Approve | Requires Human Approval |
|--------|-------------|------------------------|
| Read vault files | Yes | — |
| Update Dashboard.md | Yes | — |
| Create Plans | Yes | — |
| Write to Logs | Yes | — |
| Email to known contacts | — | Yes (always in Bronze/Silver) |
| Email to new contacts | — | Yes (always) |
| Payments of any amount | — | Yes (always) |
| Social media posts | — | Yes (always) |
| Invoice creation | — | Yes (always) |
| File deletion | — | Yes (always) |
| Bulk operations (>5 items) | — | Yes (always) |

## Working Hours
- Active monitoring: 24/7 (watchers run continuously)
- Briefings: Daily at 8:00 AM, Weekly on Monday at 7:00 AM
- Non-urgent tasks: can be queued for next business day
- Urgent tasks: process immediately regardless of time

## Error Handling
- On API failure: log error, retry once after 30 seconds, then create error report in Needs_Action
- On authentication failure: log error, alert human, pause that service
- Never retry payment operations automatically
- Never delete files to "fix" errors — quarantine instead

## Data Privacy
- Never log full credit card numbers, passwords, or API keys in vault files
- Redact sensitive data in Logs (show last 4 digits only for account numbers)
- Never send vault data to external services not listed in approved integrations
```

---

## Step 9: Create vault/Business_Goals.md

```markdown
---
last_updated: 2026-02-23
review_frequency: weekly
---

# Business Goals — Junior Huzair

## Q1 2026 Objectives

### Revenue Target
- Monthly goal: $10,000
- Current MTD: $0
- Year-to-date: $0

### Key Metrics to Track
| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Client response time | < 24 hours | > 48 hours |
| Invoice payment rate | > 90% | < 80% |
| Software costs | < $500/month | > $600/month |
| Social media posts | 3/week | < 1/week |

### Active Projects
_No active projects yet. Update this section as projects begin._

### Subscription Audit Rules
Flag for review if:
- No login/usage in 30 days
- Cost increased > 20% from last month
- Duplicate functionality with another tool
- Free alternative available for same feature

### Upcoming Deadlines
_No deadlines set. Update as needed._
```

---

## Step 10: Create src/junior_huzair/__init__.py

```python
"""Junior Huzair — Digital FTE (AI Employee)."""

__version__ = "0.1.0"
```

---

## Step 11: Create src/junior_huzair/config.py

Central configuration. Loads `.env`, exports all paths, creates missing directories on import.

```python
"""Central configuration for Junior Huzair.

Loads environment from .env, exports all vault paths, and ensures
directories exist on import. Every module imports from here.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# === Core Settings ===
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
VAULT_PATH = Path(os.getenv("VAULT_PATH", "./vault")).resolve()
DROP_FOLDER_PATH = Path(os.getenv("DROP_FOLDER_PATH", "./Drop_Folder")).resolve()

# === Vault Subdirectories ===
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

# === All vault directories (for auto-creation) ===
ALL_VAULT_DIRS = [
    VAULT_PATH,
    INBOX_PATH,
    NEEDS_ACTION_PATH,
    PLANS_PATH,
    DONE_PATH,
    PENDING_APPROVAL_PATH,
    APPROVED_PATH,
    REJECTED_PATH,
    LOGS_PATH,
    BRIEFINGS_PATH,
    ACCOUNTING_PATH,
    INVOICES_PATH,
    DRAFTS_PATH,
    IN_PROGRESS_PATH,
    IN_PROGRESS_LOCAL_PATH,
    IN_PROGRESS_CLOUD_PATH,
    UPDATES_PATH,
]

# === Ensure all directories exist ===
for d in ALL_VAULT_DIRS:
    d.mkdir(parents=True, exist_ok=True)
DROP_FOLDER_PATH.mkdir(parents=True, exist_ok=True)

# === API Keys (loaded but never logged) ===
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GMAIL_CLIENT_ID = os.getenv("GMAIL_CLIENT_ID", "")
GMAIL_CLIENT_SECRET = os.getenv("GMAIL_CLIENT_SECRET", "")
GMAIL_TOKEN_PATH = Path(os.getenv("GMAIL_TOKEN_PATH", "./token.json"))
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")
TWITTER_API_KEY = os.getenv("TWITTER_API_KEY", "")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET", "")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_SECRET = os.getenv("TWITTER_ACCESS_SECRET", "")
WHATSAPP_SESSION_PATH = Path(os.getenv("WHATSAPP_SESSION_PATH", "./whatsapp_session"))
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "junior_huzair")
ODOO_API_KEY = os.getenv("ODOO_API_KEY", "")
ODOO_USERNAME = os.getenv("ODOO_USERNAME", "admin")
FACEBOOK_PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_TOKEN", "")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
```

---

## Step 12: Create src/junior_huzair/audit.py

JSONL audit logging. Every action goes through `log_action()`.

```python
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
    """Read all log entries from today's log file.

    Returns:
        List of log entry dicts.
    """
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
    """Read all log entries for a specific date.

    Args:
        date_str: Date in YYYY-MM-DD format.

    Returns:
        List of log entry dicts.
    """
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
```

---

## Step 13: Create src/junior_huzair/utils.py

Shared utility functions.

```python
"""Shared utilities for Junior Huzair."""

from datetime import datetime, timezone


def timestamp_str() -> str:
    """Return current UTC timestamp as YYYYMMDD_HHMMSS string."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def iso_now() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def sanitize_filename(name: str) -> str:
    """Sanitize a string for use as a filename.

    Replaces spaces with underscores, removes special characters,
    and truncates to 50 characters.
    """
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
    # Collapse multiple underscores
    while "__" in safe:
        safe = safe.replace("__", "_")
    return safe.strip("_")[:50]


def build_frontmatter(**fields: str) -> str:
    """Build YAML frontmatter string from keyword arguments.

    Example:
        build_frontmatter(type="email", status="pending", priority="high")
        Returns:
            ---
            type: email
            status: pending
            priority: high
            ---
    """
    lines = ["---"]
    for key, value in fields.items():
        lines.append(f"{key}: {value}")
    lines.append("---")
    return "\n".join(lines)


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    """Parse YAML frontmatter from markdown content.

    Args:
        content: Full markdown file content.

    Returns:
        Tuple of (frontmatter_dict, body_content).
        If no frontmatter found, returns ({}, full_content).
    """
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

    body = parts[2].strip()
    return frontmatter, body
```

---

## Step 14: Create .claude/settings.json

Initial skeleton. Hooks and MCP servers will be added in later phases.

```json
{
  "permissions": {
    "allow": [
      "Read",
      "Write",
      "Edit",
      "Glob",
      "Grep",
      "Bash(uv run *)",
      "Bash(pm2 *)",
      "Bash(git *)",
      "Bash(mkdir *)",
      "Bash(ls *)",
      "Bash(cat *)",
      "Bash(claude *)"
    ]
  },
  "hooks": {},
  "mcpServers": {}
}
```

---

## Step 15: Install PM2

```bash
npm install -g pm2
```

Verify: `pm2 --version`

---

## Step 16: Create README.md

```markdown
# Junior Huzair — Digital FTE (AI Employee)

An autonomous AI Employee built for the Personal AI Employee Hackathon 2026.

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Copy environment config
cp .env.example .env
# Edit .env with your API keys

# 3. Verify setup
uv run python -c "from src.junior_huzair.config import VAULT_PATH; print(f'Vault: {VAULT_PATH}, exists: {VAULT_PATH.exists()}')"

# 4. Start the filesystem watcher (Bronze+)
uv run python watchers/filesystem_watcher.py

# 5. Start the orchestrator (Bronze+)
uv run python -m src.junior_huzair.orchestrator

# 6. Or start everything with PM2 (Silver+)
pm2 start ecosystem.config.js
```

## Architecture

- **Brain:** Claude Code (reasoning engine)
- **Memory:** Obsidian vault (`./vault/`) with structured markdown
- **Senses:** Python watchers (filesystem, Gmail, WhatsApp)
- **Hands:** FastMCP servers (email, social, Odoo, Facebook)
- **Skeleton:** Orchestrator polls vault, invokes Claude with Agent Skills

## Tiers

| Tier | Features |
|------|----------|
| Bronze | File drop → auto-process → plan → done |
| Silver | Gmail, email MCP, LinkedIn, daily briefing |
| Gold | Odoo accounting, CEO briefing, multi-platform social |
| Platinum | Cloud + Local split, always-on, vault sync |

## Safety

- `DRY_RUN=true` by default — no external actions execute
- Human-in-the-loop for all sensitive actions
- Full JSONL audit trail in `vault/Logs/`

## License

Private — Hackathon submission.
```

---

## Verification Checklist

Run these commands after completing all steps:

```bash
# 1. Config loads and vault exists
uv run python -c "from src.junior_huzair.config import VAULT_PATH, DRY_RUN; print(f'Vault: {VAULT_PATH.exists()}, DRY_RUN: {DRY_RUN}')"
# Expected: Vault: True, DRY_RUN: True

# 2. Audit logging works
uv run python -c "
from src.junior_huzair.audit import log_action, read_today_logs
log_action('test', actor='setup', target='phase_0', result='success')
logs = read_today_logs()
print(f'Logged {len(logs)} entries. Last: {logs[-1][\"action_type\"]}')
"
# Expected: Logged 1 entries. Last: test

# 3. Utils work
uv run python -c "
from src.junior_huzair.utils import build_frontmatter, parse_frontmatter
fm = build_frontmatter(type='test', status='pending')
parsed, body = parse_frontmatter(fm + '\nHello')
print(f'Parsed: {parsed}, Body: {body}')
"
# Expected: Parsed: {'type': 'test', 'status': 'pending'}, Body: Hello

# 4. Vault directories exist
uv run python -c "
from src.junior_huzair.config import ALL_VAULT_DIRS
missing = [d for d in ALL_VAULT_DIRS if not d.exists()]
print(f'All {len(ALL_VAULT_DIRS)} dirs exist: {len(missing) == 0}')
"
# Expected: All 17 dirs exist: True

# 5. CLAUDE.md is readable
uv run python -c "
from pathlib import Path
p = Path('CLAUDE.md')
print(f'CLAUDE.md exists: {p.exists()}, lines: {len(p.read_text().splitlines())}')
"
# Expected: CLAUDE.md exists: True, lines: ~160

# 6. Claude Code can read the project
claude -p "What is the vault path for this project? Read CLAUDE.md to find out."
# Expected: References ./vault/ from CLAUDE.md
```

---

## Git Commit

After all verification passes:

```bash
git add .
git commit -m "Phase 0: project scaffolding — UV, vault, config, audit, CLAUDE.md"
```

---

## Next Step

Update `CLAUDE.md` line 5 to:
```
**Active: Phase 1 (Bronze)** → Read `phases/phase-1-bronze.md` before starting work.
```

Then proceed to Phase 1.
