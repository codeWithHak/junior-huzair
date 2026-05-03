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
