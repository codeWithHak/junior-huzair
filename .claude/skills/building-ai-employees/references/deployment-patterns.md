# Deployment Patterns for AI Employees

## Local Development (Phase 0-1)

Run everything manually during development:

```bash
# Terminal 1: Filesystem watcher
uv run python watchers/filesystem_watcher.py

# Terminal 2: Orchestrator
uv run python -m src.<package>.orchestrator

# Terminal 3: Claude Code (interactive)
claude
```

---

## PM2 Process Management (Phase 2+)

### ecosystem.config.js

```javascript
module.exports = {
  apps: [
    {
      name: "orchestrator",
      script: "uv",
      args: "run python -m src.<package>.orchestrator",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
      env: { PYTHONUNBUFFERED: "1" },
    },
    {
      name: "fs-watcher",
      script: "uv",
      args: "run python watchers/filesystem_watcher.py",
      restart_delay: 3000,
      max_restarts: 10,
      autorestart: true,
      env: { PYTHONUNBUFFERED: "1" },
    },
    {
      name: "gmail-watcher",
      script: "uv",
      args: "run python watchers/gmail_watcher.py",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
      env: { PYTHONUNBUFFERED: "1" },
    },
  ],
};
```

### PM2 Commands

```bash
# Start all processes
pm2 start ecosystem.config.js

# Monitor
pm2 monit
pm2 logs

# Restart after code changes
pm2 restart all

# Auto-start on boot
pm2 startup
pm2 save

# Stop everything
pm2 stop all
pm2 delete all
```

---

## Docker Deployment (Phase 3+)

### Dockerfile (Watchers + Orchestrator)

```dockerfile
FROM python:3.13-slim

# Install UV
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install Node.js (for PM2)
RUN apt-get update && apt-get install -y curl && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    npm install -g pm2 && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

# Copy application
COPY . .

# Create vault directories
RUN uv run python -c "from src.<package>.config import *"

CMD ["pm2-runtime", "ecosystem.config.js"]
```

### docker-compose.yml (With Odoo)

```yaml
version: "3.8"

services:
  ai-employee:
    build: .
    volumes:
      - ./vault:/app/vault
      - ./Drop_Folder:/app/Drop_Folder
      - ./.env:/app/.env:ro
    restart: unless-stopped
    depends_on:
      - odoo

  odoo:
    image: odoo:18.0
    ports:
      - "8069:8069"
    environment:
      - HOST=db
      - USER=odoo
      - PASSWORD=odoo
    volumes:
      - odoo-data:/var/lib/odoo
      - odoo-addons:/mnt/extra-addons
    depends_on:
      - db

  db:
    image: postgres:16
    environment:
      - POSTGRES_DB=postgres
      - POSTGRES_PASSWORD=odoo
      - POSTGRES_USER=odoo
    volumes:
      - pg-data:/var/lib/postgresql/data

volumes:
  odoo-data:
  odoo-addons:
  pg-data:
```

---

## Cloud/Local Split (Phase 4 — Platinum)

### Architecture

```
┌─────────────────────┐        ┌─────────────────────┐
│   CLOUD SERVER      │        │   LOCAL MACHINE      │
│                     │  git   │                      │
│ Gmail watcher       │◄──────►│ WhatsApp watcher     │
│ Social drafting     │  sync  │ File watcher         │
│ Odoo read-only      │        │ Odoo write           │
│ Briefing generation │        │ Approval processing  │
│                     │        │ Email sending         │
│ Writes to:          │        │ Social posting        │
│  - Pending_Approval │        │                      │
│  - Updates/         │        │ Writes to:           │
│  - Drafts/          │        │  - Dashboard.md      │
│  - In_Progress/cloud│        │  - Done/             │
└─────────────────────┘        └─────────────────────┘
```

### Security Rules

- `.env` NEVER synced (gitignored)
- Cloud has READ-ONLY API keys where possible
- Cloud NEVER sends emails or posts directly
- Cloud NEVER processes payments
- Secrets stay on the machine that needs them

### Vault Sync (Git-based)

```python
"""vault_sync.py — Git-based vault synchronization."""
import subprocess
import time
from pathlib import Path

VAULT_PATH = Path("./vault")
SYNC_INTERVAL = 300  # 5 minutes

def sync():
    """Pull remote changes, push local changes."""
    try:
        # Pull with rebase to avoid merge commits
        subprocess.run(
            ["git", "pull", "--rebase", "origin", "main"],
            cwd=str(VAULT_PATH.parent), check=True,
            capture_output=True, text=True
        )

        # Stage vault changes
        subprocess.run(
            ["git", "add", "vault/"],
            cwd=str(VAULT_PATH.parent), check=True
        )

        # Check if there are changes to commit
        result = subprocess.run(
            ["git", "diff", "--cached", "--quiet"],
            cwd=str(VAULT_PATH.parent)
        )

        if result.returncode != 0:
            subprocess.run(
                ["git", "commit", "-m", f"vault sync {time.strftime('%Y-%m-%d %H:%M')}"],
                cwd=str(VAULT_PATH.parent), check=True
            )
            subprocess.run(
                ["git", "push", "origin", "main"],
                cwd=str(VAULT_PATH.parent), check=True
            )

    except subprocess.CalledProcessError as e:
        print(f"Sync error: {e}")

if __name__ == "__main__":
    while True:
        sync()
        time.sleep(SYNC_INTERVAL)
```

### Conflict Resolution

```python
"""conflict_resolver.py — Handle git merge conflicts in vault."""

# Rules:
# 1. Dashboard.md → LOCAL wins (single-writer principle)
# 2. Updates/ → REMOTE wins (cloud writes, local reads)
# 3. Logs/ → Keep both (append-only, rename conflicting)
# 4. Everything else → REMOTE wins, backup local version
```

### Claim-by-Move Protocol

Prevents both agents from processing the same item:

```
1. Agent sees item in Needs_Action/
2. Agent moves to In_Progress/<agent-type>/  (atomic rename)
3. If move fails (file gone) → another agent claimed it, skip
4. Process the item
5. Move to appropriate destination (Done/, Pending_Approval/, etc.)
```

---

## Cloud VM Setup

### Provisioning Script

```bash
#!/usr/bin/env bash
# cloud-setup.sh — Provision cloud VM for AI employee

set -euo pipefail

# System packages
sudo apt update && sudo apt install -y git python3 nodejs npm

# UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# PM2
sudo npm install -g pm2

# Clone project
git clone <repo-url> ~/ai-employee
cd ~/ai-employee

# Install dependencies
uv sync

# Create .env (manually add secrets)
cp .env.example .env
echo "Edit .env with cloud-specific API keys"

# Start services
pm2 start ecosystem.config.js
pm2 startup
pm2 save
```

### Nginx Reverse Proxy (for Odoo HTTPS)

```nginx
server {
    listen 443 ssl;
    server_name erp.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/erp.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/erp.yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://localhost:8069;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## Cron Jobs

### Daily Briefing (8 AM)

```bash
#!/usr/bin/env bash
# scripts/cron/daily_briefing.sh
cd /path/to/project
claude -p "Use /daily-briefing skill to generate today's briefing" \
  --allowedTools "Read,Write,Edit,Glob,Grep"
```

```cron
0 8 * * * /path/to/project/scripts/cron/daily_briefing.sh
```

### Weekly CEO Briefing (Sunday 10 PM)

```bash
#!/usr/bin/env bash
# scripts/cron/weekly_ceo_briefing.sh
cd /path/to/project
claude -p "Use /ceo-briefing skill to generate the Monday morning briefing" \
  --allowedTools "Read,Write,Edit,Glob,Grep,Bash(uv run *)"
```

```cron
0 22 * * 0 /path/to/project/scripts/cron/weekly_ceo_briefing.sh
```

### Vault Sync (Every 5 minutes — Platinum only)

```cron
*/5 * * * * cd /path/to/project && uv run python sync/vault_sync.py --once
```

---

## Health Monitoring

```python
"""health_monitor.py — Check system health."""
import subprocess
import shutil

def check_health() -> dict:
    checks = {}

    # PM2 processes
    result = subprocess.run(["pm2", "jstatus"], capture_output=True, text=True)
    checks["pm2"] = "healthy" if result.returncode == 0 else "critical"

    # Disk space
    usage = shutil.disk_usage("/")
    pct = usage.used / usage.total * 100
    checks["disk"] = "healthy" if pct < 85 else "degraded" if pct < 95 else "critical"

    # Vault writable
    try:
        test = Path("vault/.health_check")
        test.write_text("ok")
        test.unlink()
        checks["vault"] = "healthy"
    except Exception:
        checks["vault"] = "critical"

    # Queue backlog
    from src.<package>.vault_ops import count_items
    from src.<package>.config import NEEDS_ACTION_PATH
    backlog = count_items(NEEDS_ACTION_PATH)
    checks["queue"] = "healthy" if backlog < 10 else "degraded" if backlog < 50 else "critical"

    # Overall
    if "critical" in checks.values():
        checks["overall"] = "critical"
    elif "degraded" in checks.values():
        checks["overall"] = "degraded"
    else:
        checks["overall"] = "healthy"

    return checks
```

---

## Environment Variables Reference

```bash
# === Core (All deployments) ===
DRY_RUN=true                    # MUST be true until production-ready
VAULT_PATH=./vault
DROP_FOLDER_PATH=./Drop_Folder
ANTHROPIC_API_KEY=              # For Claude API calls

# === Email (Silver+) ===
GMAIL_CLIENT_ID=
GMAIL_CLIENT_SECRET=
GMAIL_REDIRECT_URI=

# === Social (Silver+) ===
LINKEDIN_ACCESS_TOKEN=
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_SECRET=

# === Accounting (Gold+) ===
ODOO_URL=http://localhost:8069
ODOO_DB=
ODOO_API_KEY=

# === Facebook/Instagram (Gold+) ===
FACEBOOK_PAGE_TOKEN=
INSTAGRAM_BUSINESS_ID=

# === Cloud Sync (Platinum) ===
GIT_REMOTE_URL=
SYNC_INTERVAL=300

# === Safety ===
RALPH_MAX_ITERATIONS=10         # Stop hook iteration limit
```
