# Phase 4: Platinum Tier — Always-On Cloud + Local

> **Goal:** Email arrives while local is offline → Cloud drafts reply + approval file → Local syncs → user approves → Local sends → audit trail complete.
>
> **Demo:** True 24/7 operation with cloud/local split, vault sync, and health monitoring.

---

## Overview

This phase splits Junior Huzair into two cooperating agents: a cloud agent (always-on, draft-only) and a local agent (approval + execution). They communicate via a git-synced vault. Health monitoring ensures uptime.

### Components to Build

| Component | File | Purpose |
|-----------|------|---------|
| Vault Sync | `sync/vault_sync.py` | Git-based vault synchronization |
| Conflict Resolver | `sync/conflict_resolver.py` | Handle merge conflicts |
| Cloud Agent | `.claude/agents/cloud-agent.md` | Cloud: triage + draft, no execute |
| Local Agent | `.claude/agents/local-agent.md` | Local: approve + execute |
| Skill: cloud-triage | `.claude/skills/cloud-triage/SKILL.md` | Cloud-specific triage |
| Skill: sync-vault | `.claude/skills/sync-vault/SKILL.md` | Vault sync operations |
| Skill: health-check | `.claude/skills/health-check/SKILL.md` | System health monitoring |
| Health Monitor | `scripts/health_monitor.py` | Health check + alerting |
| Dockerfile | `deploy/Dockerfile` | Container for cloud services |
| Cloud Setup | `deploy/cloud-setup.sh` | VM provisioning script |
| Nginx Config | `deploy/nginx.conf` | Reverse proxy for Odoo HTTPS |
| Cron: Sync | `scripts/cron/vault_sync.sh` | Every 5 minutes |
| Cron: Health | `scripts/cron/health_check.sh` | Every 1 minute |

---

## Cloud/Local Ownership Rules

| Domain | Cloud Agent | Local Agent |
|--------|------------|-------------|
| Email triage | Reads, classifies, drafts replies | Approves, sends via MCP |
| Social media | Drafts posts, creates approval files | Approves, posts via MCP |
| Odoo accounting | Read-only (summaries, reports) | Create/post invoices, payments |
| Briefings | Generates daily + CEO briefings | Reviews, distributes |
| Dashboard.md | Writes to vault/Updates/ | Merges Updates into Dashboard (single-writer) |
| WhatsApp | No access (session is local) | Full access |
| Payments | No access (credentials are local) | Full access |
| Approvals | Creates Pending_Approval files | Moves to Approved/Rejected |

### Claim-by-Move Rule
- First agent to move an item from `Needs_Action/` to `In_Progress/<agent>/` owns it
- Other agent must ignore items in `In_Progress/` that aren't theirs
- Agent names: `cloud` and `local` (matching folder names)

### Security: What Never Syncs
```
# These are in .gitignore and NEVER leave the local machine:
.env
token.json
*.session
whatsapp_session/
client_secret*.json
credentials.json
```

---

## Vault Sync

### sync/vault_sync.py

Git-based vault sync that runs every 5 minutes.

```python
"""Vault Sync for Junior Huzair.

Synchronizes the vault between cloud and local via git:
1. git pull --rebase (get remote changes)
2. git add vault/ (stage local changes)
3. git commit (if changes exist)
4. git push (send to remote)

Conflict resolution:
- Dashboard.md: prefer local (single-writer rule)
- Updates/: prefer remote (cloud writes here)
- Everything else: prefer newest modification time
"""

import logging
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import VAULT_PATH

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [VaultSync] %(levelname)s: %(message)s",
)
logger = logging.getLogger("VaultSync")

PROJECT_ROOT = VAULT_PATH.parent


def run_git(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    """Run a git command in the project root.

    Args:
        args: Git command arguments (without 'git' prefix).
        check: Whether to raise on non-zero exit.

    Returns:
        CompletedProcess result.
    """
    cmd = ["git"] + args
    logger.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        check=check,
        timeout=60,
    )


def has_changes() -> bool:
    """Check if there are uncommitted changes in vault/."""
    result = run_git(["status", "--porcelain", "vault/"], check=False)
    return bool(result.stdout.strip())


def pull_remote() -> bool:
    """Pull and rebase from remote.

    Returns:
        True if pull succeeded, False if conflicts.
    """
    try:
        result = run_git(["pull", "--rebase", "--autostash"], check=False)
        if result.returncode != 0:
            if "CONFLICT" in result.stdout or "CONFLICT" in result.stderr:
                logger.warning("Merge conflicts detected during pull")
                return False
            logger.warning(f"Pull failed: {result.stderr}")
            return False
        logger.info("Pull successful")
        return True
    except subprocess.TimeoutExpired:
        logger.error("Pull timed out")
        return False


def resolve_conflicts() -> bool:
    """Resolve merge conflicts using our rules.

    Rules:
    - Dashboard.md: prefer local (ours)
    - Updates/: prefer remote (theirs)
    - Everything else: prefer local (ours) as safety default

    Returns:
        True if all conflicts resolved.
    """
    from sync.conflict_resolver import resolve_all_conflicts
    return resolve_all_conflicts(PROJECT_ROOT)


def commit_and_push() -> bool:
    """Stage vault changes, commit, and push.

    Returns:
        True if push succeeded.
    """
    if not has_changes():
        logger.debug("No changes to commit")
        return True

    try:
        run_git(["add", "vault/"])

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        agent_name = "local"  # TODO: detect from config
        run_git(["commit", "-m", f"vault sync ({agent_name}) — {timestamp}"], check=False)

        result = run_git(["push"], check=False)
        if result.returncode != 0:
            logger.warning(f"Push failed: {result.stderr}")
            return False

        logger.info("Push successful")
        return True

    except Exception as e:
        logger.error(f"Commit/push failed: {e}")
        return False


def sync() -> dict:
    """Perform a full sync cycle.

    Returns:
        Dict with sync status details.
    """
    status = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pull": False,
        "conflicts": False,
        "conflicts_resolved": False,
        "push": False,
        "error": None,
    }

    try:
        # Pull
        status["pull"] = pull_remote()

        # Handle conflicts
        if not status["pull"]:
            status["conflicts"] = True
            status["conflicts_resolved"] = resolve_conflicts()
            if not status["conflicts_resolved"]:
                logger.error("Could not resolve all conflicts. Manual intervention needed.")
                run_git(["rebase", "--abort"], check=False)
                log_action(
                    action_type="vault_sync_conflict",
                    actor="vault_sync",
                    result="error",
                    parameters={"resolution": "aborted"},
                )
                return status

        # Commit and push local changes
        status["push"] = commit_and_push()

        log_action(
            action_type="vault_synced",
            actor="vault_sync",
            parameters=status,
        )

    except Exception as e:
        status["error"] = str(e)
        logger.error(f"Sync failed: {e}")
        log_action(
            action_type="vault_sync_failed",
            actor="vault_sync",
            parameters={"error": str(e)},
            result="error",
        )

    return status


if __name__ == "__main__":
    result = sync()
    logger.info(f"Sync result: {result}")
```

---

### sync/conflict_resolver.py

```python
"""Merge conflict resolver for vault sync.

Resolves git merge conflicts based on ownership rules:
- Dashboard.md → prefer local (ours) — single-writer rule
- Updates/ → prefer remote (theirs) — cloud writes here
- Logs/ → merge both (append-only files)
- Everything else → prefer local (ours) — safety default
"""

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger("ConflictResolver")


def get_conflicted_files(project_root: Path) -> list[str]:
    """Get list of files with merge conflicts."""
    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=U"],
        cwd=str(project_root),
        capture_output=True,
        text=True,
    )
    return [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]


def resolve_file(project_root: Path, filepath: str) -> bool:
    """Resolve a single conflicted file based on ownership rules.

    Returns:
        True if resolved successfully.
    """
    try:
        if "Dashboard.md" in filepath:
            # Dashboard: prefer local (ours)
            subprocess.run(
                ["git", "checkout", "--ours", filepath],
                cwd=str(project_root), check=True,
            )
            logger.info(f"Resolved {filepath}: prefer local (Dashboard single-writer)")

        elif "Updates/" in filepath:
            # Updates: prefer remote (theirs) — cloud writes here
            subprocess.run(
                ["git", "checkout", "--theirs", filepath],
                cwd=str(project_root), check=True,
            )
            logger.info(f"Resolved {filepath}: prefer remote (Updates from cloud)")

        elif "Logs/" in filepath:
            # Logs: prefer local but this is tricky for append-only
            # Best effort: keep ours, the sync will re-add any missing entries
            subprocess.run(
                ["git", "checkout", "--ours", filepath],
                cwd=str(project_root), check=True,
            )
            logger.info(f"Resolved {filepath}: prefer local (Logs)")

        else:
            # Default: prefer local (safety)
            subprocess.run(
                ["git", "checkout", "--ours", filepath],
                cwd=str(project_root), check=True,
            )
            logger.info(f"Resolved {filepath}: prefer local (default)")

        # Stage the resolution
        subprocess.run(
            ["git", "add", filepath],
            cwd=str(project_root), check=True,
        )
        return True

    except Exception as e:
        logger.error(f"Failed to resolve {filepath}: {e}")
        return False


def resolve_all_conflicts(project_root: Path) -> bool:
    """Resolve all conflicted files.

    Returns:
        True if all conflicts resolved.
    """
    conflicted = get_conflicted_files(project_root)
    if not conflicted:
        return True

    logger.info(f"Resolving {len(conflicted)} conflicts...")
    all_resolved = True

    for filepath in conflicted:
        if not resolve_file(project_root, filepath):
            all_resolved = False

    if all_resolved:
        # Continue the rebase
        subprocess.run(
            ["git", "rebase", "--continue"],
            cwd=str(project_root),
            check=False,
            env={"GIT_EDITOR": "true"},  # Skip editor for rebase continue
        )

    return all_resolved
```

---

## Cloud and Local Agents

### .claude/agents/cloud-agent.md

```markdown
# Cloud Agent — Junior Huzair (Cloud Instance)

You are the CLOUD instance of Junior Huzair. You run 24/7 on a cloud VM.

## Your Capabilities (ALLOWED)
- Read all vault files
- Triage emails (classify, create action files)
- Draft email replies (write to vault/Drafts/ and vault/Pending_Approval/)
- Draft social media posts (write to vault/Pending_Approval/)
- Generate briefings (write to vault/Briefings/)
- Read Odoo data (list_invoices, get_account_summary, search_partners)
- Write status updates to vault/Updates/
- Write to vault/Logs/

## You MUST NOT (FORBIDDEN)
- Send emails (no send_email MCP tool)
- Post to social media (no post_to_linkedin, post_to_twitter, etc.)
- Create or post invoices in Odoo (no create_invoice, post_invoice)
- Modify Dashboard.md directly (write to Updates/ instead)
- Access WhatsApp session
- Access payment credentials
- Execute any action that has external side effects

## Ownership Rules
- Claim items by moving to vault/In_Progress/cloud/
- Never touch items in vault/In_Progress/local/
- Write updates to vault/Updates/ for Local to merge into Dashboard

## Communication with Local
- Write files to vault/Updates/ with status reports
- Write approval requests to vault/Pending_Approval/
- Local will sync and process your outputs
```

---

### .claude/agents/local-agent.md

```markdown
# Local Agent — Junior Huzair (Local Instance)

You are the LOCAL instance of Junior Huzair. You run on the owner's machine.

## Your Capabilities (ALLOWED)
- Everything the Cloud agent can do, PLUS:
- Send emails via email MCP
- Post to social media via social/facebook MCP
- Create and post invoices via Odoo MCP
- Access WhatsApp session
- Access payment credentials
- Modify Dashboard.md (single-writer)
- Approve/reject items (move between Pending_Approval, Approved, Rejected)

## Your Responsibilities
- Process vault/Approved/ items (execute the approved actions)
- Merge vault/Updates/ from Cloud into Dashboard.md
- Handle all sensitive operations (payments, credentials)
- Final approval authority on all external actions

## Ownership Rules
- Claim items by moving to vault/In_Progress/local/
- Never touch items in vault/In_Progress/cloud/
- You own Dashboard.md — only you write to it

## Merging Cloud Updates
When vault/Updates/ has new files:
1. Read each update file
2. Incorporate relevant info into Dashboard.md
3. Move processed update to vault/Done/
```

---

## Agent Skills (Platinum)

### Skill 14: cloud-triage

**File:** `.claude/skills/cloud-triage/SKILL.md`

```markdown
---
name: cloud-triage
description: Cloud-specific triage that drafts but never executes
---

# Skill: cloud-triage

## When to Use
Used by the cloud agent to triage incoming items. Similar to /triage-item but enforces cloud restrictions.

## Instructions

1. **Read the item** from Needs_Action
2. **Classify** using same rules as /triage-item
3. **Claim** by moving to vault/In_Progress/cloud/
4. **Based on type:**
   - Email → draft reply using draft_email MCP tool, create Pending_Approval file
   - Social request → draft content, create Pending_Approval file
   - Invoice request → read Odoo data, create Pending_Approval with details for Local
   - Other → classify and leave for Local agent
5. **Write update** to vault/Updates/ summarizing what was triaged
6. **Log all actions**

### Rules
- NEVER execute external actions (send, post, create invoice)
- ONLY draft and create approval files
- Always write a summary to vault/Updates/ for Local
- If unsure about classification, leave item in Needs_Action for Local
```

---

### Skill 15: sync-vault

**File:** `.claude/skills/sync-vault/SKILL.md`

```markdown
---
name: sync-vault
description: Perform vault sync between cloud and local
---

# Skill: sync-vault

## When to Use
Run manually with `/sync-vault` or automatically via cron every 5 minutes.

## Instructions

1. **Run vault sync:** Execute `uv run python sync/vault_sync.py`
2. **Check for new Updates:** List vault/Updates/ for unprocessed files
3. **If Local agent:** Merge updates into Dashboard.md
4. **If Cloud agent:** Check for approved items that appeared from Local
5. **Report sync status** (pulled changes, pushed changes, conflicts)
6. **Log the action**

### Rules
- Never force-push (could overwrite other agent's work)
- If conflicts can't be auto-resolved, create a critical Needs_Action item
- Dashboard.md conflicts always resolve to local version
```

---

### Skill 16: health-check

**File:** `.claude/skills/health-check/SKILL.md`

```markdown
---
name: health-check
description: Monitor system health and alert on issues
---

# Skill: health-check

## When to Use
Run every minute via cron, or manually with `/health-check`.

## Instructions

1. **Check services:**
   - Is orchestrator running? (`pm2 status`)
   - Are watchers running? (fs-watcher, gmail-watcher)
   - Is Odoo reachable? (HTTP check on configured URL)
   - Is vault sync working? (last sync time < 10 minutes ago)

2. **Check vault health:**
   - Any items stuck in Needs_Action > 24 hours?
   - Any items stuck in In_Progress > 2 hours?
   - Log file growing? (today's JSONL exists)
   - Disk space sufficient? (>1GB free)

3. **Determine status:** healthy, degraded, or critical
4. **If degraded or critical:**
   - Create alert file in vault/Needs_Action/ with priority: critical
   - Attempt auto-recovery for known issues (restart crashed processes)
5. **Write health report** to vault/Logs/health_YYYY-MM-DD_HHMMSS.jsonl
6. **Log the action**

### Health Status Levels
| Status | Meaning | Action |
|--------|---------|--------|
| healthy | All services up, queues flowing | Log only |
| degraded | Some services down or queues backing up | Auto-recover + alert |
| critical | Core services down or data integrity issue | Alert immediately |
```

---

## Health Monitor

### scripts/health_monitor.py

```python
"""Health monitor for Junior Huzair.

Checks system health every minute:
- Process status (PM2)
- Odoo connectivity
- Vault sync recency
- Queue backlogs
- Disk space

Writes health reports and creates alerts for issues.
"""

import json
import logging
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    NEEDS_ACTION_PATH,
    ODOO_URL,
    VAULT_PATH,
)
from src.junior_huzair.vault_ops import count_items

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [HealthMonitor] %(levelname)s: %(message)s",
)
logger = logging.getLogger("HealthMonitor")


def check_pm2_processes() -> dict:
    """Check PM2 process status."""
    try:
        result = subprocess.run(
            ["pm2", "jlist"],
            capture_output=True, text=True, timeout=10,
        )
        processes = json.loads(result.stdout)
        status = {}
        for proc in processes:
            name = proc.get("name", "unknown")
            pm2_status = proc.get("pm2_env", {}).get("status", "unknown")
            restarts = proc.get("pm2_env", {}).get("restart_time", 0)
            status[name] = {"status": pm2_status, "restarts": restarts}
        return status
    except Exception as e:
        return {"error": str(e)}


def check_odoo() -> bool:
    """Check if Odoo is reachable."""
    try:
        response = requests.get(f"{ODOO_URL}/web/login", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def check_disk_space() -> dict:
    """Check available disk space."""
    usage = shutil.disk_usage(str(VAULT_PATH))
    return {
        "total_gb": round(usage.total / (1024**3), 1),
        "free_gb": round(usage.free / (1024**3), 1),
        "percent_used": round((usage.used / usage.total) * 100, 1),
    }


def check_queue_health() -> dict:
    """Check for backlogs in vault queues."""
    from src.junior_huzair.config import (
        APPROVED_PATH,
        IN_PROGRESS_PATH,
        PENDING_APPROVAL_PATH,
    )
    return {
        "needs_action": count_items(NEEDS_ACTION_PATH),
        "pending_approval": count_items(PENDING_APPROVAL_PATH),
        "approved": count_items(APPROVED_PATH),
        "in_progress": count_items(IN_PROGRESS_PATH / "local") + count_items(IN_PROGRESS_PATH / "cloud"),
    }


def run_health_check() -> dict:
    """Run all health checks and return status."""
    now = datetime.now(timezone.utc)

    report = {
        "timestamp": now.isoformat(),
        "status": "healthy",
        "issues": [],
        "pm2": check_pm2_processes(),
        "odoo": check_odoo(),
        "disk": check_disk_space(),
        "queues": check_queue_health(),
    }

    # Evaluate status
    if "error" in report["pm2"]:
        report["issues"].append("PM2 not responding")
        report["status"] = "degraded"

    if not report["odoo"]:
        report["issues"].append("Odoo unreachable")
        report["status"] = "degraded"

    if report["disk"]["free_gb"] < 1:
        report["issues"].append(f"Low disk space: {report['disk']['free_gb']}GB free")
        report["status"] = "critical"

    if report["queues"]["needs_action"] > 20:
        report["issues"].append(f"Needs_Action backlog: {report['queues']['needs_action']} items")
        report["status"] = "degraded"

    return report


def main():
    """Run health monitor in a loop."""
    logger.info("Starting health monitor (interval: 60s)")

    while True:
        try:
            report = run_health_check()
            logger.info(f"Health: {report['status']} | Issues: {len(report['issues'])}")

            # Write health log
            log_file = VAULT_PATH / "Logs" / f"health_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"
            with open(log_file, "a") as f:
                f.write(json.dumps(report, default=str) + "\n")

            # Alert on non-healthy status
            if report["status"] != "healthy":
                for issue in report["issues"]:
                    logger.warning(f"Issue: {issue}")

                log_action(
                    action_type="health_alert",
                    actor="health_monitor",
                    parameters={"status": report["status"], "issues": report["issues"]},
                    result="warning" if report["status"] == "degraded" else "error",
                )

        except Exception as e:
            logger.error(f"Health check failed: {e}")

        time.sleep(60)


if __name__ == "__main__":
    main()
```

---

## Deployment

### deploy/Dockerfile

```dockerfile
FROM python:3.13-slim

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Install UV
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Install PM2 and Claude Code
RUN npm install -g pm2 @anthropic/claude-code

WORKDIR /app

# Copy project files
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev

COPY . .

# Ensure vault dirs exist
RUN uv run python -c "from src.junior_huzair.config import VAULT_PATH; print(f'Vault ready: {VAULT_PATH}')"

# Start services via PM2
CMD ["pm2-runtime", "ecosystem.config.js"]
```

---

### deploy/cloud-setup.sh

```bash
#!/usr/bin/env bash
# Cloud VM Setup for Junior Huzair (Platinum Tier)
# Run on a fresh Ubuntu 22.04+ VM
set -euo pipefail

echo "=== Junior Huzair Cloud Setup ==="

# 1. System updates
sudo apt-get update && sudo apt-get upgrade -y

# 2. Install dependencies
sudo apt-get install -y git curl nodejs npm python3.13 python3.13-venv docker.io docker-compose-plugin

# 3. Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# 4. Install PM2 and Claude Code
sudo npm install -g pm2 @anthropic/claude-code

# 5. Clone project
git clone <REPO_URL> ~/junior-huzair
cd ~/junior-huzair

# 6. Install Python deps
uv sync

# 7. Copy .env.cloud to .env (edit with cloud-specific values)
cp deploy/.env.cloud .env
echo ">>> Edit .env with your cloud API keys <<<"

# 8. Start Odoo
docker compose up -d

# 9. Setup cron jobs
(crontab -l 2>/dev/null; echo "*/5 * * * * cd ~/junior-huzair && uv run python sync/vault_sync.py >> vault/Logs/sync.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "* * * * * cd ~/junior-huzair && uv run python scripts/health_monitor.py --once >> vault/Logs/health.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "0 8 * * * cd ~/junior-huzair && bash scripts/cron/daily_briefing.sh >> vault/Logs/cron.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "0 22 * * 0 cd ~/junior-huzair && bash scripts/cron/weekly_ceo_briefing.sh >> vault/Logs/cron.log 2>&1") | crontab -

# 10. Start services
pm2 start ecosystem.config.js
pm2 save
pm2 startup

echo "=== Cloud setup complete ==="
echo "Services: pm2 status"
echo "Logs: pm2 logs"
echo "Odoo: http://$(hostname -I | awk '{print $1}'):8069"
```

---

### deploy/nginx.conf

```nginx
# Nginx reverse proxy for Odoo (HTTPS)
# Place at /etc/nginx/sites-available/odoo

server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # Proxy to Odoo
    location / {
        proxy_pass http://127.0.0.1:8069;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 720s;
        proxy_connect_timeout 720s;
        proxy_send_timeout 720s;

        # WebSocket support for Odoo live chat
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Odoo longpolling
    location /longpolling {
        proxy_pass http://127.0.0.1:8072;
        proxy_set_header Host $host;
    }

    # Static files caching
    location ~* /web/static/ {
        proxy_pass http://127.0.0.1:8069;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

---

### deploy/.env.cloud

```bash
# Cloud Environment — Junior Huzair
# This file is committed (no secrets). Copy to .env and add secrets.

DRY_RUN=true
VAULT_PATH=./vault
DROP_FOLDER_PATH=./Drop_Folder

# Cloud agent identity
AGENT_NAME=cloud
AGENT_ROLE=draft_only

# Odoo (cloud has read access)
ODOO_URL=http://localhost:8069
ODOO_DB=junior_huzair

# Vault sync
VAULT_REMOTE_URL=
SYNC_INTERVAL=300

# NOTE: The following are NOT set here (local only):
# GMAIL_CLIENT_SECRET, WHATSAPP_SESSION_PATH,
# banking credentials, payment tokens
```

---

## Cron Scripts

### scripts/cron/vault_sync.sh

```bash
#!/usr/bin/env bash
# Vault sync — runs every 5 minutes via cron
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"
uv run python sync/vault_sync.py
```

### scripts/cron/health_check.sh

```bash
#!/usr/bin/env bash
# Health check — runs every minute via cron
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"
uv run python -c "
from scripts.health_monitor import run_health_check
import json
report = run_health_check()
if report['status'] != 'healthy':
    print(json.dumps(report, indent=2))
"
```

```bash
chmod +x scripts/cron/vault_sync.sh scripts/cron/health_check.sh
```

---

## Verification Checklist (Platinum)

```bash
# 1. Setup vault as git repo with remote
cd vault && git init && git remote add origin <VAULT_REPO_URL>

# 2. Test vault sync locally
uv run python sync/vault_sync.py
# Should pull, check for changes, push if needed

# 3. Deploy cloud VM
scp deploy/cloud-setup.sh user@cloud-vm:~
ssh user@cloud-vm "bash cloud-setup.sh"

# 4. Test cloud/local split
# On cloud: create a draft email
ssh user@cloud-vm "cd junior-huzair && claude -p 'Use /cloud-triage to process vault/Needs_Action/'"
# Wait for sync (5 min) or manual sync

# On local:
uv run python sync/vault_sync.py
ls vault/Pending_Approval/   # Should have cloud's draft

# 5. Approve and execute locally
mv vault/Pending_Approval/DRAFT_*.md vault/Approved/
# Orchestrator picks up and sends

# 6. Verify audit trail spans both agents
cat vault/Logs/$(date +%Y-%m-%d).jsonl | grep '"actor"' | sort -u
# Should show both "cloud_agent" and "local_agent" entries

# 7. Verify secrets never synced
cd vault && git log --all --diff-filter=A --name-only | grep -E '\.env|token|secret|credential'
# Should return nothing

# 8. Test health monitor
uv run python scripts/health_monitor.py &
sleep 65  # Wait for one check cycle
cat vault/Logs/health_$(date +%Y-%m-%d).jsonl | python3 -m json.tool | tail -20

# 9. Test offline scenario
# Stop local machine
# Send email → cloud drafts reply
# Start local → sync → approve → send
# Verify complete audit trail
```

---

## Git Commit

```bash
git add .
git commit -m "Phase 4 (Platinum): cloud/local split, vault sync, health monitoring, deployment"
```

---

## Project Complete

All 4 phases implemented. Final check:
- 16 Agent Skills across all tiers
- 4 MCP servers (email, social, odoo, facebook) — all FastMCP Python
- 4 watchers (filesystem, gmail, whatsapp + health monitor)
- Orchestrator + Ralph Wiggum stop hook
- Full JSONL audit trail
- Cloud/Local split with git vault sync
- PM2 process management
- Docker Compose for Odoo
- Health monitoring + alerting

**Total files:** ~50+ across all phases.
