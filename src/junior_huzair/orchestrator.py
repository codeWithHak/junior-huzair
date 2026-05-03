"""Orchestrator for Junior Huzair.

Polls vault/Needs_Action/ and vault/Approved/ every 30 seconds.
When items are found, invokes Claude Code via `claude -p` with the
appropriate skill. All invocations are audit-logged.
"""

import logging
import subprocess
import time
from pathlib import Path

from .audit import log_action
from .config import APPROVED_PATH, DRY_RUN, IN_PROGRESS_LOCAL_PATH, NEEDS_ACTION_PATH, VAULT_PATH
from .vault_ops import count_items, list_folder, move_to_folder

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
        "Read,Write,Edit,Glob,Grep,Bash(uv run *),Bash(rm *),Bash(mv *)",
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

    # Move items to In_Progress BEFORE invoking Claude
    # This prevents re-processing if Claude fails to delete originals
    claimed_items = []
    for item in items:
        try:
            new_path = move_to_folder(item, IN_PROGRESS_LOCAL_PATH, actor="orchestrator")
            claimed_items.append(new_path)
            logger.info(f"Claimed: {item.name} -> In_Progress/local/")
        except Exception as e:
            logger.error(f"Failed to claim {item.name}: {e}")

    if not claimed_items:
        return 0

    # Build prompt listing claimed items
    item_list = "\n".join(f"  - {f}" for f in claimed_items)
    prompt = f"""You are Junior Huzair, an AI employee. Use the /process-inbox skill.

There are {len(claimed_items)} items in vault/In_Progress/local/ that need processing:
{item_list}

Process all items following the process-inbox skill instructions.
Read vault/Company_Handbook.md for rules before making decisions.

For each item:
1. Read the file.
2. If it requires approval: Write a NEW file to vault/Pending_Approval/ explaining what approval is needed.
3. If it can be handled directly: Write a NEW file to vault/Done/ with status "done".
4. DELETE the original from vault/In_Progress/local/ using Bash: rm "<file_path>"

IMPORTANT RULES:
- NEVER write files to vault/Needs_Action/ or vault/Approved/ — those are input folders only.
- ONLY write to vault/Done/, vault/Pending_Approval/, vault/Plans/, or vault/Logs/.
- You MUST delete each source file after processing it.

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
        # Move to In_Progress before invoking Claude (prevents re-processing)
        try:
            claimed = move_to_folder(item, IN_PROGRESS_LOCAL_PATH, actor="orchestrator")
            logger.info(f"Claimed approved item: {item.name} -> In_Progress/local/")
        except Exception as e:
            logger.error(f"Failed to claim {item.name}: {e}")
            continue

        prompt = f"""You are Junior Huzair, an AI employee.

An approved item needs to be executed:
File: {claimed}

Steps:
1. Read the file at the path above.
2. Determine the approved action from its frontmatter and body.
3. Execute the action (respecting DRY_RUN mode — if DRY_RUN is true, log what you WOULD do).
4. Write the completed file to vault/Done/ with status updated to "done".
5. Delete the original using Bash: rm "{claimed}"

IMPORTANT RULES:
- NEVER write files to vault/Approved/ or vault/Needs_Action/ — those are input folders only.
- ONLY write to vault/Done/, vault/Pending_Approval/, vault/Plans/, or vault/Logs/.
- You MUST delete the source file after processing."""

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
