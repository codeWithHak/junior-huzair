# Phase 1: Bronze Tier — Foundation

> **Goal:** Drop a file → watcher creates action item → orchestrator invokes Claude → Claude reads vault, creates plan, processes item, moves to Done. All via Agent Skills.
>
> **Demo:** Full autonomous loop from file drop to completion with audit trail.

---

## Overview

This phase builds 4 Agent Skills, the filesystem watcher, the orchestrator, vault operations library, and the Ralph Wiggum stop hook. After this phase, Junior Huzair can autonomously process files dropped into `Drop_Folder/`.

### Components to Build

| Component | File | Purpose |
|-----------|------|---------|
| Skill: process-inbox | `.claude/skills/process-inbox/SKILL.md` | Process all Needs_Action items |
| Skill: create-plan | `.claude/skills/create-plan/SKILL.md` | Create Plan.md from action item |
| Skill: update-dashboard | `.claude/skills/update-dashboard/SKILL.md` | Update Dashboard.md status |
| Skill: triage-item | `.claude/skills/triage-item/SKILL.md` | Classify and route a single item |
| Base Watcher | `watchers/base_watcher.py` | Abstract base class for all watchers |
| FS Watcher | `watchers/filesystem_watcher.py` | Watch Drop_Folder for new files |
| Orchestrator | `src/junior_huzair/orchestrator.py` | Poll vault, invoke Claude |
| Vault Ops | `src/junior_huzair/vault_ops.py` | Move/create/read vault files |
| Ralph Wiggum | `scripts/hooks/stop_hook.sh` | Stop hook to keep Claude working |
| Settings | `.claude/settings.json` | Register stop hook |

---

## Agent Skills

### Skill 1: process-inbox

**File:** `.claude/skills/process-inbox/SKILL.md`

```markdown
---
name: process-inbox
description: Process all items in vault/Needs_Action/ folder
---

# Skill: process-inbox

## When to Use
Invoke this skill when there are unprocessed items in `vault/Needs_Action/`. The orchestrator calls this automatically, or you can run it manually with `/process-inbox`.

## Instructions

You are Junior Huzair, an AI employee. Process all pending items in the Needs_Action folder.

### Steps

1. **Read rules:** Open `vault/Company_Handbook.md` and review the approval thresholds and communication rules.

2. **List items:** Use Glob to find all `.md` files in `vault/Needs_Action/` (ignore `.gitkeep`).

3. **For each item:**
   a. Read the file and parse its YAML frontmatter.
   b. Determine the item type from frontmatter (`type` field): email, file_drop, whatsapp, task, invoice, etc.
   c. Assess priority and whether it requires human approval (check Company_Handbook.md thresholds).
   d. **If requires approval:**
      - Create an approval request file in `vault/Pending_Approval/` with frontmatter documenting the proposed action.
      - Move the original item to `vault/In_Progress/local/`.
      - Log via audit: action_type="approval_requested", approval_status="pending".
   e. **If can be handled directly:**
      - Execute the action (create plan, update records, etc.).
      - Move the item to `vault/Done/`.
      - Log via audit: action_type="item_processed", result="success".

4. **Update Dashboard:** After processing all items, invoke the `/update-dashboard` skill.

5. **Log summary:** Write a summary log entry with counts: processed, approved, pending.

### Rules
- NEVER skip audit logging for any action.
- NEVER execute external actions (send email, post social) — those require MCP tools from Silver tier.
- If an item's type is unrecognized, move it to Pending_Approval with a note asking the human to classify it.
- If a file is malformed (no frontmatter), create frontmatter with type="unknown" and status="pending", then process normally.
- Always check DRY_RUN status. If DRY_RUN is true, log what WOULD happen but still move files.

### Output
- Items processed and moved to Done/ or Pending_Approval/
- Dashboard.md updated
- Audit entries in vault/Logs/
```

---

### Skill 2: create-plan

**File:** `.claude/skills/create-plan/SKILL.md`

```markdown
---
name: create-plan
description: Create a structured Plan.md from an action item
---

# Skill: create-plan

## When to Use
Invoke this skill when an action item requires a multi-step plan before execution. Use `/create-plan <file_path>` with the path to the action item.

## Instructions

You are Junior Huzair. Create a structured plan file for the given action item.

### Steps

1. **Read the action item:** Open the file at the given path. Parse frontmatter and body content.

2. **Read context:**
   - Read `vault/Business_Goals.md` for current objectives and priorities.
   - Read `vault/Company_Handbook.md` for rules and constraints.

3. **Analyze the request:** Determine:
   - What is the objective?
   - What steps are needed?
   - Which steps require approval?
   - What resources/tools are needed?
   - What is the priority and deadline?

4. **Create the plan file** at `vault/Plans/PLAN_<topic>_<timestamp>.md`:

```
---
type: plan
status: pending
priority: <from_analysis>
created: <ISO_timestamp>
source_file: <original_file_path>
requires_approval: <true_if_any_step_needs_approval>
---

# Plan: <Objective Title>

## Source
Created from: `<original_file_path>`

## Objective
<Clear one-paragraph description of what this plan accomplishes>

## Steps
- [ ] Step 1: <description>
- [ ] Step 2: <description>
- [ ] Step 3: <description> ⚠️ REQUIRES APPROVAL
- [ ] Step 4: <description>

## Resources Needed
- <Tool or access required>

## Approval Required
<List steps that need human approval and why>

## Success Criteria
- <How to verify the plan was executed correctly>

## Notes
- <Any additional context or caveats>
```

5. **Log the action:** audit log with action_type="plan_created".

6. **Update the source item:** Add a note to the original file referencing the plan.

### Rules
- Plan filenames: `PLAN_<topic>_<YYYYMMDD_HHMMSS>.md` — topic is sanitized (no spaces, max 30 chars).
- Every plan MUST have frontmatter with all required fields.
- If the action item is simple (single step, no approval needed), skip plan creation and just process it directly.
- Steps requiring external actions (email, payment, social post) MUST be marked with ⚠️ REQUIRES APPROVAL.

### Output
- Plan file in `vault/Plans/`
- Audit log entry
- Source item updated with plan reference
```

---

### Skill 3: update-dashboard

**File:** `.claude/skills/update-dashboard/SKILL.md`

```markdown
---
name: update-dashboard
description: Update Dashboard.md with current vault status
---

# Skill: update-dashboard

## When to Use
Invoke this skill after processing items, completing tasks, or when a status update is needed. Use `/update-dashboard`.

## Instructions

You are Junior Huzair. Update the Dashboard.md with the current state of the vault.

### Steps

1. **Count items in each folder:** Use Glob to count `.md` files (excluding `.gitkeep`) in:
   - `vault/Needs_Action/`
   - `vault/Pending_Approval/`
   - `vault/Approved/`
   - `vault/In_Progress/local/`
   - `vault/In_Progress/cloud/`
   - `vault/Plans/` (only status: pending)
   - `vault/Done/` (count only today's items)

2. **List recent Done items:** Read the 5 most recently modified files in `vault/Done/`. Extract their type and a short description from frontmatter.

3. **Read Business Goals:** Open `vault/Business_Goals.md` and extract current priorities and deadlines.

4. **Check for alerts:** Look for:
   - Items in Needs_Action older than 24 hours (overdue)
   - Items in Pending_Approval older than 48 hours (stale approvals)
   - Any error entries in today's audit log

5. **Update Dashboard.md:** Rewrite `vault/Dashboard.md` with the following sections:

```
---
last_updated: <ISO_timestamp>
updated_by: junior_huzair
---

# Dashboard — Junior Huzair

## System Status
- **Mode:** <DRY_RUN or LIVE>
- **Active Phase:** <from CLAUDE.md>
- **Last Updated:** <human-readable timestamp>

## Queue Summary
| Folder | Count |
|--------|-------|
| Needs_Action | <count> |
| Pending_Approval | <count> |
| Approved | <count> |
| In_Progress | <count> |
| Plans (pending) | <count> |

## ⚠️ Alerts
<List any overdue items, stale approvals, or errors. If none, write "No alerts.">

## Recent Activity (Today)
<Bulleted list of items completed today with timestamps>

## Today's Priorities
<Based on Business_Goals.md and current queue>

## Weekly Progress
- Done this week: <count>
- Plans created: <count>
- Approvals pending: <count>
```

6. **Log the action:** audit log with action_type="dashboard_updated".

### Rules
- Dashboard.md is the ONLY file this skill writes to (besides logs).
- Always preserve the frontmatter schema.
- If a folder is empty, show count as 0, not "empty".
- Alerts section should highlight actionable items, not just stats.
- Keep the dashboard concise — no more than 60 lines.

### Output
- Updated `vault/Dashboard.md`
- Audit log entry
```

---

### Skill 4: triage-item

**File:** `.claude/skills/triage-item/SKILL.md`

```markdown
---
name: triage-item
description: Classify and route a single item based on its content
---

# Skill: triage-item

## When to Use
Invoke this skill to classify a single file and route it to the correct folder. Use `/triage-item <file_path>`.

## Instructions

You are Junior Huzair. Classify the given item and route it appropriately.

### Steps

1. **Read the item:** Open the file at the given path. Parse frontmatter and body.

2. **Classify the item:** Determine:
   - **Type:** email, file_drop, whatsapp, task, invoice, social_post, report, unknown
   - **Urgency:** critical (needs immediate action), high (today), medium (this week), low (when available)
   - **Requires approval:** true/false based on Company_Handbook.md thresholds
   - **Suggested action:** reply, forward, create_invoice, create_plan, archive, escalate

3. **Update frontmatter:** Add or update the classification fields in the file's frontmatter:
   ```yaml
   type: <classified_type>
   priority: <urgency_level>
   requires_approval: <true/false>
   suggested_action: <action>
   triaged_at: <ISO_timestamp>
   triaged_by: junior_huzair
   ```

4. **Route the item:**
   - **If requires_approval = true:** Move to `vault/Pending_Approval/` with a note explaining what approval is needed.
   - **If suggested_action = create_plan:** Invoke `/create-plan <file_path>` and move original to `vault/Plans/`.
   - **If suggested_action = archive:** Move directly to `vault/Done/` (item needs no processing).
   - **If can be processed directly:** Leave in `vault/Needs_Action/` for `/process-inbox` to handle.
   - **If type = unknown:** Move to `vault/Pending_Approval/` with a note asking human to classify.

5. **Log the action:** audit log with action_type="item_triaged", including classification details in parameters.

### Classification Rules

| Content Contains | Type | Default Priority | Requires Approval |
|-----------------|------|-----------------|-------------------|
| "invoice", "payment", "$", "amount" | invoice | high | true |
| "urgent", "asap", "deadline" | task | critical | false |
| "from:", "subject:", email headers | email | medium | true |
| "whatsapp", chat format | whatsapp | medium | true |
| ".pdf", ".xlsx", ".csv" attachment refs | file_drop | medium | false |
| "post", "linkedin", "social" | social_post | low | true |
| None of the above | unknown | medium | true |

### Rules
- Never change the file's body content — only update frontmatter.
- If frontmatter already has a `triaged_by` field, skip (already triaged).
- Always log the classification decision with reasoning.
- When in doubt, set requires_approval=true (safer).

### Output
- Item classified with updated frontmatter
- Item routed to correct folder (or left for process-inbox)
- Audit log entry with classification details
```

---

## Watchers

### watchers/__init__.py

```python
"""Watcher modules for Junior Huzair."""
```

### watchers/base_watcher.py

Abstract base class for all watchers.

```python
"""Abstract base class for all Junior Huzair watchers.

All watchers inherit from BaseWatcher and implement:
- check_for_updates(): detect new items from a source
- create_action_file(): write .md file to Needs_Action
"""

import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import NEEDS_ACTION_PATH, VAULT_PATH


class BaseWatcher(ABC):
    """Base class for all watchers.

    Subclasses must implement check_for_updates() and create_action_file().
    The run() method handles the polling loop, error recovery, and logging.
    """

    def __init__(self, check_interval: int = 60):
        """Initialize the watcher.

        Args:
            check_interval: Seconds between checks (default 60).
        """
        self.vault_path = VAULT_PATH
        self.needs_action = NEEDS_ACTION_PATH
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        self.is_running = False

    @abstractmethod
    def check_for_updates(self) -> list:
        """Check the source for new items to process.

        Returns:
            List of new items (format depends on watcher type).
        """

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create a .md action file in Needs_Action from the given item.

        Args:
            item: An item from check_for_updates().

        Returns:
            Path to the created .md file.
        """

    def on_start(self) -> None:
        """Called once when the watcher starts. Override for setup logic."""

    def on_stop(self) -> None:
        """Called once when the watcher stops. Override for cleanup logic."""

    def run(self) -> None:
        """Main polling loop. Runs until interrupted."""
        self.is_running = True
        watcher_name = self.__class__.__name__

        self.logger.info(f"Starting {watcher_name} (interval: {self.check_interval}s)")
        log_action(
            action_type="watcher_started",
            actor=watcher_name.lower(),
            target=watcher_name,
            parameters={"check_interval": self.check_interval},
        )

        self.on_start()

        try:
            while self.is_running:
                try:
                    items = self.check_for_updates()
                    for item in items:
                        try:
                            filepath = self.create_action_file(item)
                            self.logger.info(f"Created action file: {filepath.name}")
                            log_action(
                                action_type="action_file_created",
                                actor=watcher_name.lower(),
                                target=str(filepath),
                            )
                        except Exception as e:
                            self.logger.error(f"Failed to create action file: {e}")
                            log_action(
                                action_type="action_file_failed",
                                actor=watcher_name.lower(),
                                parameters={"error": str(e)},
                                result="error",
                            )
                except Exception as e:
                    self.logger.error(f"Error checking for updates: {e}")
                    log_action(
                        action_type="watcher_error",
                        actor=watcher_name.lower(),
                        parameters={"error": str(e)},
                        result="error",
                    )

                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.logger.info(f"Stopping {watcher_name} (keyboard interrupt)")
        finally:
            self.is_running = False
            self.on_stop()
            log_action(
                action_type="watcher_stopped",
                actor=watcher_name.lower(),
                target=watcher_name,
            )
```

---

### watchers/filesystem_watcher.py

Watches `Drop_Folder/` for new files using the `watchdog` library.

```python
"""Filesystem watcher for Drop_Folder.

Uses the watchdog library to detect new files dropped into Drop_Folder/.
On detection:
1. Creates a metadata .md file in vault/Needs_Action/
2. Copies the original file to vault/Inbox/ for reference
3. Logs the action via audit.py
"""

import logging
import shutil
import sys
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    DROP_FOLDER_PATH,
    INBOX_PATH,
    NEEDS_ACTION_PATH,
)
from src.junior_huzair.utils import build_frontmatter, iso_now, sanitize_filename, timestamp_str

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("FilesystemWatcher")


class DropFolderHandler(FileSystemEventHandler):
    """Handles file creation events in Drop_Folder."""

    def __init__(self):
        super().__init__()
        self.processed = set()

    def on_created(self, event):
        """Called when a file is created in Drop_Folder."""
        if event.is_directory:
            return

        source = Path(event.src_path)

        # Skip hidden files and .gitkeep
        if source.name.startswith(".") or source.name == ".gitkeep":
            return

        # Avoid processing the same file twice (watchdog can fire multiple events)
        if source.name in self.processed:
            return
        self.processed.add(source.name)

        logger.info(f"New file detected: {source.name}")

        try:
            # Wait briefly for file to finish writing
            time.sleep(0.5)

            # 1. Copy original to Inbox for reference
            inbox_dest = INBOX_PATH / source.name
            if inbox_dest.exists():
                inbox_dest = INBOX_PATH / f"{source.stem}_{timestamp_str()}{source.suffix}"
            shutil.copy2(source, inbox_dest)
            logger.info(f"Copied to Inbox: {inbox_dest.name}")

            # 2. Read file content (first 500 chars for preview)
            try:
                content_preview = source.read_text(encoding="utf-8", errors="replace")[:500]
            except Exception:
                content_preview = f"[Binary file: {source.suffix}, size: {source.stat().st_size} bytes]"

            # 3. Create action file in Needs_Action
            safe_name = sanitize_filename(source.stem)
            action_filename = f"FILE_{safe_name}_{timestamp_str()}.md"
            action_path = NEEDS_ACTION_PATH / action_filename

            file_size = source.stat().st_size
            frontmatter = build_frontmatter(
                type="file_drop",
                status="pending",
                priority="medium",
                created=iso_now(),
                actor="filesystem_watcher",
                requires_approval="false",
                original_name=source.name,
                original_path=str(source),
                file_size=str(file_size),
                inbox_copy=str(inbox_dest),
            )

            body = f"""
# File Drop: {source.name}

## Details
- **Original name:** {source.name}
- **Size:** {file_size:,} bytes
- **Type:** {source.suffix or 'no extension'}
- **Inbox copy:** `{inbox_dest}`

## Content Preview
```
{content_preview}
```

## Suggested Actions
- [ ] Review file content
- [ ] Classify and process
- [ ] Move to appropriate project folder
"""
            action_path.write_text(frontmatter + "\n" + body, encoding="utf-8")
            logger.info(f"Created action file: {action_filename}")

            # 4. Audit log
            log_action(
                action_type="file_dropped",
                actor="filesystem_watcher",
                target=str(action_path),
                parameters={
                    "original_name": source.name,
                    "file_size": file_size,
                    "inbox_copy": str(inbox_dest),
                    "action_file": str(action_path),
                },
            )

        except Exception as e:
            logger.error(f"Failed to process {source.name}: {e}")
            log_action(
                action_type="file_drop_failed",
                actor="filesystem_watcher",
                target=str(source),
                parameters={"error": str(e)},
                result="error",
            )


def main():
    """Start the filesystem watcher on Drop_Folder."""
    logger.info(f"Watching: {DROP_FOLDER_PATH}")
    logger.info(f"Action files go to: {NEEDS_ACTION_PATH}")

    # Ensure directories exist
    DROP_FOLDER_PATH.mkdir(parents=True, exist_ok=True)
    NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
    INBOX_PATH.mkdir(parents=True, exist_ok=True)

    handler = DropFolderHandler()
    observer = Observer()
    observer.schedule(handler, str(DROP_FOLDER_PATH), recursive=False)
    observer.start()

    log_action(
        action_type="watcher_started",
        actor="filesystem_watcher",
        target=str(DROP_FOLDER_PATH),
    )

    try:
        logger.info("Filesystem watcher running. Press Ctrl+C to stop.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping filesystem watcher...")
        observer.stop()

    observer.join()
    log_action(
        action_type="watcher_stopped",
        actor="filesystem_watcher",
        target=str(DROP_FOLDER_PATH),
    )
    logger.info("Filesystem watcher stopped.")


if __name__ == "__main__":
    main()
```

---

## Vault Operations

### src/junior_huzair/vault_ops.py

Utility functions for moving, creating, and reading vault files.

```python
"""Vault file operations for Junior Huzair.

Provides utilities for moving files between vault folders, creating
structured markdown files with frontmatter, and reading vault contents.
"""

import shutil
from pathlib import Path

from .audit import log_action
from .config import (
    APPROVED_PATH,
    DONE_PATH,
    NEEDS_ACTION_PATH,
    PENDING_APPROVAL_PATH,
    REJECTED_PATH,
    VAULT_PATH,
)
from .utils import iso_now, parse_frontmatter


def move_to_folder(file_path: Path, destination_folder: Path, actor: str = "junior_huzair") -> Path:
    """Move a file to a vault folder, updating its frontmatter status.

    Args:
        file_path: Path to the file to move.
        destination_folder: Target vault folder.
        actor: Who is performing the move.

    Returns:
        Path to the file in its new location.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    destination_folder.mkdir(parents=True, exist_ok=True)
    dest_path = destination_folder / file_path.name

    # Handle name conflicts
    if dest_path.exists():
        stem = file_path.stem
        suffix = file_path.suffix
        counter = 1
        while dest_path.exists():
            dest_path = destination_folder / f"{stem}_{counter}{suffix}"
            counter += 1

    # Update frontmatter status based on destination
    status_map = {
        str(DONE_PATH): "done",
        str(PENDING_APPROVAL_PATH): "pending_approval",
        str(APPROVED_PATH): "approved",
        str(REJECTED_PATH): "rejected",
        str(NEEDS_ACTION_PATH): "pending",
    }
    new_status = status_map.get(str(destination_folder), "in_progress")

    # Read and update content
    content = file_path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(content)
    frontmatter["status"] = new_status
    frontmatter["moved_at"] = iso_now()
    frontmatter["moved_by"] = actor

    # Rebuild file with updated frontmatter
    fm_lines = ["---"]
    for key, value in frontmatter.items():
        fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    updated_content = "\n".join(fm_lines) + "\n\n" + body

    dest_path.write_text(updated_content, encoding="utf-8")
    file_path.unlink()

    log_action(
        action_type="file_moved",
        actor=actor,
        target=str(dest_path),
        parameters={
            "from": str(file_path),
            "to": str(dest_path),
            "new_status": new_status,
        },
    )

    return dest_path


def move_to_done(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Done/."""
    return move_to_folder(file_path, DONE_PATH, actor)


def move_to_pending_approval(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Pending_Approval/."""
    return move_to_folder(file_path, PENDING_APPROVAL_PATH, actor)


def move_to_approved(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Approved/."""
    return move_to_folder(file_path, APPROVED_PATH, actor)


def list_folder(folder: Path, extension: str = ".md") -> list[Path]:
    """List files in a vault folder, excluding .gitkeep.

    Args:
        folder: Vault folder to list.
        extension: File extension to filter (default ".md").

    Returns:
        List of file paths, sorted by modification time (newest first).
    """
    if not folder.exists():
        return []

    files = [
        f for f in folder.iterdir()
        if f.is_file() and f.suffix == extension and f.name != ".gitkeep"
    ]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)


def count_items(folder: Path) -> int:
    """Count .md files in a vault folder (excluding .gitkeep)."""
    return len(list_folder(folder))


def read_vault_file(file_path: Path) -> tuple[dict[str, str], str]:
    """Read a vault file and return parsed frontmatter + body.

    Args:
        file_path: Path to the .md file.

    Returns:
        Tuple of (frontmatter_dict, body_string).
    """
    content = file_path.read_text(encoding="utf-8")
    return parse_frontmatter(content)


def create_vault_file(
    folder: Path,
    filename: str,
    body: str,
    actor: str = "junior_huzair",
    **frontmatter_fields: str,
) -> Path:
    """Create a new .md file in a vault folder with frontmatter.

    Args:
        folder: Target vault folder.
        filename: Name for the file (without path).
        body: Markdown body content.
        actor: Who is creating the file.
        **frontmatter_fields: Key-value pairs for YAML frontmatter.

    Returns:
        Path to the created file.
    """
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / filename

    # Build frontmatter
    fm_lines = ["---"]
    for key, value in frontmatter_fields.items():
        fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    content = "\n".join(fm_lines) + "\n\n" + body

    file_path.write_text(content, encoding="utf-8")

    log_action(
        action_type="file_created",
        actor=actor,
        target=str(file_path),
        parameters={"folder": folder.name, "filename": filename},
    )

    return file_path
```

---

## Orchestrator

### src/junior_huzair/orchestrator.py

The heartbeat of Junior Huzair. Polls vault folders and invokes Claude.

```python
"""Orchestrator for Junior Huzair.

Polls vault/Needs_Action/ and vault/Approved/ every 30 seconds.
When items are found, invokes Claude Code via `claude -p` with the
appropriate skill. All invocations are audit-logged.
"""

import logging
import subprocess
import sys
import time
from pathlib import Path

from .audit import log_action
from .config import APPROVED_PATH, DRY_RUN, NEEDS_ACTION_PATH, VAULT_PATH
from .vault_ops import count_items, list_folder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Orchestrator] %(levelname)s: %(message)s",
)
logger = logging.getLogger("Orchestrator")

POLL_INTERVAL = 30  # seconds


def invoke_claude(prompt: str, skill_name: str = "") -> str:
    """Invoke Claude Code with a prompt via CLI.

    Args:
        prompt: The full prompt to send to Claude.
        skill_name: Name of the skill being invoked (for logging).

    Returns:
        Claude's output as a string.
    """
    log_action(
        action_type="claude_invoked",
        actor="orchestrator",
        target=skill_name or "claude",
        parameters={"prompt_length": len(prompt), "dry_run": DRY_RUN},
    )

    cmd = [
        "claude",
        "-p",
        prompt,
        "--allowedTools",
        "Read,Write,Edit,Glob,Grep,Bash(uv run *)",
    ]

    logger.info(f"Invoking Claude (skill: {skill_name or 'general'})...")
    logger.debug(f"Prompt: {prompt[:200]}...")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            cwd=str(VAULT_PATH.parent),  # project root
        )

        output = result.stdout.strip()
        if result.returncode != 0:
            logger.warning(f"Claude returned non-zero exit code: {result.returncode}")
            logger.warning(f"Stderr: {result.stderr[:500]}")
            log_action(
                action_type="claude_error",
                actor="orchestrator",
                target=skill_name,
                parameters={"exit_code": result.returncode, "stderr": result.stderr[:500]},
                result="error",
            )
        else:
            log_action(
                action_type="claude_completed",
                actor="orchestrator",
                target=skill_name,
                parameters={"output_length": len(output)},
            )

        return output

    except subprocess.TimeoutExpired:
        logger.error("Claude invocation timed out (5 min)")
        log_action(
            action_type="claude_timeout",
            actor="orchestrator",
            target=skill_name,
            result="error",
        )
        return ""
    except FileNotFoundError:
        logger.error("Claude CLI not found. Is it installed? Run: npm install -g @anthropic/claude-code")
        log_action(
            action_type="claude_not_found",
            actor="orchestrator",
            result="error",
        )
        return ""


def process_needs_action() -> int:
    """Check Needs_Action folder and invoke Claude to process items.

    Returns:
        Number of items found.
    """
    items = list_folder(NEEDS_ACTION_PATH)
    if not items:
        return 0

    count = len(items)
    logger.info(f"Found {count} items in Needs_Action")

    # Build prompt listing all items
    item_list = "\n".join(f"  - {f.name}" for f in items)
    prompt = f"""You are Junior Huzair, an AI employee. Use the /process-inbox skill.

There are {count} items in vault/Needs_Action/ that need processing:
{item_list}

Process all items following the process-inbox skill instructions.
Read vault/Company_Handbook.md for rules before making decisions.
Log all actions. Update the dashboard when done."""

    invoke_claude(prompt, skill_name="process-inbox")
    return count


def process_approved() -> int:
    """Check Approved folder and invoke Claude to execute approved items.

    Returns:
        Number of items found.
    """
    items = list_folder(APPROVED_PATH)
    if not items:
        return 0

    count = len(items)
    logger.info(f"Found {count} approved items to execute")

    for item in items:
        prompt = f"""You are Junior Huzair, an AI employee.

An item has been approved by the human and needs to be executed:
File: {item}

Read the file, determine the approved action from its frontmatter,
execute the action (respecting DRY_RUN mode), then move the file to vault/Done/.
Log all actions via audit."""

        invoke_claude(prompt, skill_name="process-approved")

    return count


def run_orchestrator() -> None:
    """Main orchestrator loop."""
    logger.info("=" * 60)
    logger.info("Junior Huzair Orchestrator Starting")
    logger.info(f"  Vault: {VAULT_PATH}")
    logger.info(f"  DRY_RUN: {DRY_RUN}")
    logger.info(f"  Poll interval: {POLL_INTERVAL}s")
    logger.info("=" * 60)

    log_action(
        action_type="orchestrator_started",
        actor="orchestrator",
        parameters={"poll_interval": POLL_INTERVAL, "dry_run": DRY_RUN},
    )

    try:
        while True:
            # Check Needs_Action
            needs_count = process_needs_action()

            # Check Approved
            approved_count = process_approved()

            if needs_count == 0 and approved_count == 0:
                logger.debug("No items to process. Sleeping...")

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        logger.info("Orchestrator stopped by user.")
        log_action(
            action_type="orchestrator_stopped",
            actor="orchestrator",
        )


if __name__ == "__main__":
    run_orchestrator()
```

---

## Ralph Wiggum Stop Hook

### scripts/hooks/stop_hook.sh

The stop hook that keeps Claude working until `Needs_Action/` is empty.

```bash
#!/usr/bin/env bash
# Ralph Wiggum Stop Hook for Junior Huzair
#
# Registered in .claude/settings.json under hooks.Stop
#
# Behavior:
#   - Reads JSON input from stdin (Claude sends hook context)
#   - Counts .md files in vault/Needs_Action/
#   - If items remain AND we haven't exceeded max iterations:
#       Exit code 2 = block exit, keep Claude working
#   - If empty OR max iterations reached:
#       Exit code 0 = allow exit
#
# Safety:
#   - Max iteration counter prevents infinite loops
#   - Counter file: /tmp/junior_huzair_ralph_counter
#   - Counter is cleaned up on successful exit

set -euo pipefail

VAULT_PATH="./vault"
NEEDS_ACTION="${VAULT_PATH}/Needs_Action"
APPROVED="${VAULT_PATH}/Approved"
COUNTER_FILE="/tmp/junior_huzair_ralph_counter"
MAX_ITERATIONS=10

# Read current iteration count
if [ -f "$COUNTER_FILE" ]; then
    CURRENT=$(cat "$COUNTER_FILE")
else
    CURRENT=0
fi

# Count .md files (excluding .gitkeep)
NEEDS_COUNT=$(find "$NEEDS_ACTION" -name "*.md" -not -name ".gitkeep" 2>/dev/null | wc -l)
APPROVED_COUNT=$(find "$APPROVED" -name "*.md" -not -name ".gitkeep" 2>/dev/null | wc -l)
TOTAL=$((NEEDS_COUNT + APPROVED_COUNT))

# Log current state
echo "[Ralph Wiggum] Iteration: $CURRENT/$MAX_ITERATIONS | Needs_Action: $NEEDS_COUNT | Approved: $APPROVED_COUNT" >&2

# Check if we should keep going
if [ "$TOTAL" -gt 0 ] && [ "$CURRENT" -lt "$MAX_ITERATIONS" ]; then
    # Items remain and we haven't hit the limit — block exit
    NEXT=$((CURRENT + 1))
    echo "$NEXT" > "$COUNTER_FILE"
    echo "[Ralph Wiggum] Items remaining ($TOTAL). Continuing... (iteration $NEXT/$MAX_ITERATIONS)" >&2
    exit 2
else
    # Either no items or hit max iterations — allow exit
    if [ "$CURRENT" -ge "$MAX_ITERATIONS" ]; then
        echo "[Ralph Wiggum] Max iterations ($MAX_ITERATIONS) reached. Allowing exit." >&2
    else
        echo "[Ralph Wiggum] All items processed. Allowing exit." >&2
    fi
    # Clean up counter
    rm -f "$COUNTER_FILE"
    exit 0
fi
```

Make it executable:
```bash
chmod +x scripts/hooks/stop_hook.sh
```

---

## Updated .claude/settings.json (with Ralph Wiggum hook)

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
      "Bash(claude *)",
      "Bash(chmod *)"
    ]
  },
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "bash scripts/hooks/stop_hook.sh"
          }
        ]
      }
    ]
  },
  "mcpServers": {}
}
```

---

## Example: End-to-End Flow

Here's exactly what happens when a user drops a file:

### 1. User drops file
```bash
echo "Please process this invoice for Client A, $1500" > Drop_Folder/invoice_client_a.txt
```

### 2. Filesystem Watcher detects it
```
2026-02-23 14:30:01 [FilesystemWatcher] INFO: New file detected: invoice_client_a.txt
2026-02-23 14:30:01 [FilesystemWatcher] INFO: Copied to Inbox: invoice_client_a.txt
2026-02-23 14:30:01 [FilesystemWatcher] INFO: Created action file: FILE_invoice_client_a_20260223_143001.md
```

### 3. Action file created in vault/Needs_Action/
```markdown
---
type: file_drop
status: pending
priority: medium
created: 2026-02-23T14:30:01Z
actor: filesystem_watcher
requires_approval: false
original_name: invoice_client_a.txt
file_size: 52
---

# File Drop: invoice_client_a.txt

## Content Preview
Please process this invoice for Client A, $1500

## Suggested Actions
- [ ] Review file content
- [ ] Classify and process
```

### 4. Orchestrator detects the item (within 30 seconds)
```
2026-02-23 14:30:31 [Orchestrator] INFO: Found 1 items in Needs_Action
2026-02-23 14:30:31 [Orchestrator] INFO: Invoking Claude (skill: process-inbox)...
```

### 5. Claude processes via /process-inbox skill
- Reads Company_Handbook.md → sees invoice requires approval
- Creates approval file in `vault/Pending_Approval/`:

```markdown
---
type: approval_request
status: pending_approval
priority: high
created: 2026-02-23T14:30:35Z
action: create_invoice
requires_approval: true
source_file: vault/Needs_Action/FILE_invoice_client_a_20260223_143001.md
---

# Approval Required: Invoice for Client A

## Proposed Action
Create and send invoice to Client A for $1,500.

## To Approve
Move this file to vault/Approved/

## To Reject
Move this file to vault/Rejected/
```

- Moves original to `vault/In_Progress/local/`
- Updates Dashboard.md via /update-dashboard

### 6. Audit trail in vault/Logs/2026-02-23.jsonl
```json
{"timestamp":"2026-02-23T14:30:01Z","action_type":"file_dropped","actor":"filesystem_watcher","target":"vault/Needs_Action/FILE_invoice_client_a_20260223_143001.md","parameters":{"original_name":"invoice_client_a.txt"},"result":"success","approval_status":"not_required"}
{"timestamp":"2026-02-23T14:30:31Z","action_type":"claude_invoked","actor":"orchestrator","target":"process-inbox","parameters":{"prompt_length":284},"result":"success","approval_status":"not_required"}
{"timestamp":"2026-02-23T14:30:35Z","action_type":"approval_requested","actor":"junior_huzair","target":"vault/Pending_Approval/APPROVAL_invoice_client_a_20260223_143035.md","parameters":{},"result":"success","approval_status":"pending"}
{"timestamp":"2026-02-23T14:30:36Z","action_type":"dashboard_updated","actor":"junior_huzair","target":"vault/Dashboard.md","parameters":{},"result":"success","approval_status":"not_required"}
```

### 7. Human approves
```bash
# In Obsidian or terminal:
mv vault/Pending_Approval/APPROVAL_invoice_client_a_20260223_143035.md vault/Approved/
```

### 8. Orchestrator detects approval, invokes Claude to execute
The approved action is processed and the file moves to `vault/Done/`.

---

## Verification Checklist (Bronze)

Run these tests after implementing all Bronze components:

```bash
# 1. Start filesystem watcher in background
uv run python watchers/filesystem_watcher.py &
WATCHER_PID=$!

# 2. Drop a test file
echo "Test: process this task" > Drop_Folder/test_task.txt
sleep 2

# 3. Verify action file was created
ls vault/Needs_Action/FILE_test_task_*.md
# Expected: one .md file

# 4. Verify Inbox copy exists
ls vault/Inbox/test_task.txt
# Expected: file exists

# 5. Verify audit log entry
cat vault/Logs/$(date +%Y-%m-%d).jsonl
# Expected: file_dropped entry

# 6. Test orchestrator (short run)
timeout 35 uv run python -m src.junior_huzair.orchestrator || true
# Expected: "Found 1 items in Needs_Action" log

# 7. Test vault_ops
uv run python -c "
from src.junior_huzair.vault_ops import list_folder, count_items
from src.junior_huzair.config import NEEDS_ACTION_PATH
items = list_folder(NEEDS_ACTION_PATH)
print(f'Needs_Action has {count_items(NEEDS_ACTION_PATH)} items')
for f in items: print(f'  - {f.name}')
"

# 8. Test skill directly (interactive)
# Run: claude
# Type: /process-inbox

# 9. Clean up
kill $WATCHER_PID 2>/dev/null
```

---

## Git Commit

After all verification passes:

```bash
git add .
git commit -m "Phase 1 (Bronze): skills, watchers, orchestrator, Ralph Wiggum"
```

---

## Next Step

Update `CLAUDE.md` line 5 to:
```
**Active: Phase 2 (Silver)** → Read `phases/phase-2-silver.md` before starting work.
```

Then proceed to Phase 2.
