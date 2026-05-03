# Component Patterns for AI Employees

## Watcher Patterns

### Base Watcher (Abstract Class)

```python
"""Abstract base class — all watchers inherit from this."""
import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path
from <package>.audit import log_action
from <package>.config import NEEDS_ACTION_PATH, VAULT_PATH

class BaseWatcher(ABC):
    def __init__(self, check_interval: int = 60):
        self.vault_path = VAULT_PATH
        self.needs_action = NEEDS_ACTION_PATH
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        self.is_running = False

    @abstractmethod
    def check_for_updates(self) -> list:
        """Detect new items from source. Return list."""

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create .md file in Needs_Action from item."""

    def run(self):
        self.is_running = True
        name = self.__class__.__name__
        self.logger.info(f"Starting {name} (interval: {self.check_interval}s)")
        log_action("watcher_started", name.lower(), name)
        try:
            while self.is_running:
                try:
                    for item in self.check_for_updates():
                        try:
                            path = self.create_action_file(item)
                            log_action("action_file_created", name.lower(), str(path))
                        except Exception as e:
                            log_action("action_file_failed", name.lower(),
                                       parameters={"error": str(e)}, result="error")
                except Exception as e:
                    log_action("watcher_error", name.lower(),
                               parameters={"error": str(e)}, result="error")
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            pass
        finally:
            self.is_running = False
            log_action("watcher_stopped", name.lower(), name)
```

### Filesystem Watcher (watchdog)

```python
"""Watch a folder for new file drops."""
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class DropFolderHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        if source.name.startswith("."):
            return
        # 1. Copy to Inbox/ (backup)
        # 2. Create .md in Needs_Action/ with frontmatter
        # 3. Audit log

# Main:
observer = Observer()
observer.schedule(handler, str(DROP_FOLDER_PATH), recursive=False)
observer.start()
```

### Gmail Watcher

```python
"""Poll Gmail API for unread important emails."""
# Uses google-api-python-client with OAuth2
# Polls every 2 minutes: query="is:unread is:important"
# Tracks processed IDs in memory (set)
# Creates: EMAIL_<subject>_<timestamp>.md with frontmatter:
#   type: email, from, to, subject, message_id, priority
# Re-authenticates on token expiry
```

### WhatsApp Watcher (Playwright)

```python
"""Monitor WhatsApp Web for priority messages."""
# Uses Playwright persistent context (headless)
# Checks every 30 seconds
# Priority keywords: urgent, asap, invoice, payment, help, deadline
# Creates: WHATSAPP_<sender>_<timestamp>.md
# NOTE: Be aware of WhatsApp ToS
```

### Custom Watcher Template

For any new data source (Slack, Jira, webhook, etc.):

```python
class CustomWatcher(BaseWatcher):
    def __init__(self):
        super().__init__(check_interval=60)  # Adjust per source
        self.processed_ids = set()
        # Initialize API client

    def check_for_updates(self) -> list:
        # Call API
        # Filter new items (not in processed_ids)
        # Return list of item dicts
        pass

    def create_action_file(self, item) -> Path:
        # Build frontmatter with type-specific fields
        # Write to Needs_Action/
        # Add to processed_ids
        # Return path
        pass
```

---

## Orchestrator Pattern

```python
"""Main polling loop — invokes Claude via CLI."""
import subprocess
import time
from .audit import log_action
from .config import APPROVED_PATH, DRY_RUN, NEEDS_ACTION_PATH
from .vault_ops import list_folder

POLL_INTERVAL = 30

def invoke_claude(prompt: str, skill_name: str = "") -> str:
    log_action("claude_invoked", "orchestrator", skill_name,
               {"prompt_length": len(prompt)})
    cmd = [
        "claude", "-p", prompt,
        "--allowedTools", "Read,Write,Edit,Glob,Grep,Bash(uv run *)",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=300, cwd=str(PROJECT_ROOT))
        if result.returncode != 0:
            log_action("claude_error", "orchestrator", skill_name,
                       {"exit_code": result.returncode}, result="error")
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        log_action("claude_timeout", "orchestrator", skill_name, result="error")
        return ""

def run_orchestrator():
    while True:
        # Process new items
        for item in list_folder(NEEDS_ACTION_PATH):
            invoke_claude(f"Use /process-inbox skill on {item}", "process-inbox")

        # Execute approved items
        for item in list_folder(APPROVED_PATH):
            invoke_claude(f"Execute approved action: {item}", "process-approved")

        time.sleep(POLL_INTERVAL)
```

---

## MCP Server Pattern (FastMCP)

```python
"""Template for any MCP server."""
from fastmcp import FastMCP
from <package>.audit import log_action
from <package>.config import DRY_RUN

mcp = FastMCP("Server Name")

@mcp.tool()
def action_name(param1: str, param2: str = "") -> str:
    """Docstring becomes tool description for Claude."""

    # 1. Log the request
    log_action("action_requested", "server_name",
               parameters={"param1": param1})

    # 2. Check DRY_RUN
    if DRY_RUN:
        log_action("action_dry_run", "server_name", result="dry_run")
        return f"[DRY RUN] Would execute action with {param1}"

    # 3. Check credentials
    if not API_KEY:
        return "Error: credentials not configured"

    # 4. Execute
    try:
        result = external_api_call(param1, param2)
        log_action("action_completed", "server_name",
                   parameters={"result_id": result.id})
        return f"Success: {result}"
    except Exception as e:
        log_action("action_failed", "server_name",
                   parameters={"error": str(e)}, result="error")
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
```

Register in `.claude/settings.json`:
```json
"mcpServers": {
    "server-name": {
        "command": "uv",
        "args": ["run", "python", "mcp_servers/server_name.py"]
    }
}
```

---

## Ralph Wiggum Stop Hook

```bash
#!/usr/bin/env bash
# Keeps Claude working until queues are empty
set -euo pipefail

VAULT_PATH="./vault"
COUNTER_FILE="/tmp/ai_employee_ralph_counter"
MAX_ITERATIONS="${RALPH_MAX_ITERATIONS:-10}"

CURRENT=0
[ -f "$COUNTER_FILE" ] && CURRENT=$(cat "$COUNTER_FILE")

# Count items in actionable folders
NEEDS=$(find "$VAULT_PATH/Needs_Action" -name "*.md" ! -name ".gitkeep" 2>/dev/null | wc -l)
APPROVED=$(find "$VAULT_PATH/Approved" -name "*.md" ! -name ".gitkeep" 2>/dev/null | wc -l)
TOTAL=$((NEEDS + APPROVED))

if [ "$TOTAL" -gt 0 ] && [ "$CURRENT" -lt "$MAX_ITERATIONS" ]; then
    echo "$((CURRENT + 1))" > "$COUNTER_FILE"
    exit 2  # Block exit
else
    rm -f "$COUNTER_FILE"
    exit 0  # Allow exit
fi
```

---

## PM2 Ecosystem Config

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
    },
    // Add more watchers as needed
  ],
};
```
