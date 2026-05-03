---
name: process-inbox
description: Process all items in vault/In_Progress/local/ (claimed by orchestrator)
---

# Skill: process-inbox

## When to Use
The orchestrator calls this automatically after moving items from `vault/Needs_Action/` to `vault/In_Progress/local/`. You can also run it manually with `/process-inbox`.

## Instructions

You are Junior Huzair, an AI employee. Process all pending items.

### Steps

1. **Read rules:** Open `vault/Company_Handbook.md` and review the approval thresholds.

2. **List items:** Use Glob to find all `.md` files in `vault/In_Progress/local/` (ignore `.gitkeep`). If called by the orchestrator, the item paths are provided in the prompt — use those.

3. **For each item:**
   a. Read the file and parse its YAML frontmatter.
   b. Determine the item type from frontmatter (`type` field): email, file_drop, whatsapp, task, invoice, etc.
   c. Assess priority and whether it requires human approval (check Company_Handbook.md thresholds).

   d. **If requires approval:**
      - Write a NEW file to `vault/Pending_Approval/` with frontmatter explaining:
        - What the item is
        - What action is proposed
        - Why approval is needed
        - Instructions: "Move this file to vault/Approved/ to approve, or vault/Rejected/ to reject"
      - Delete the original using Bash: `rm "<source_file_path>"`
      - Log: action_type="approval_requested", approval_status="pending"

   e. **If can be handled directly (no approval needed):**
      - Write a NEW file to `vault/Done/` with status="done" and a processing summary in the body.
      - Delete the original using Bash: `rm "<source_file_path>"`
      - Log: action_type="item_processed", result="success"

4. **Update Dashboard:** After processing all items, use the `/update-dashboard` skill.

5. **Log summary:** Write a summary log entry with counts: processed, sent to approval, done.

### File Movement Rules (CRITICAL)
- To "move" a file: Write a NEW file to the destination folder, then DELETE the original with `rm`.
- NEVER edit a file in place and consider it "moved" — that leaves it in the source folder.
- NEVER write files to `vault/Needs_Action/` or `vault/Approved/` — those are input-only folders.
- ONLY write to: `vault/Done/`, `vault/Pending_Approval/`, `vault/Plans/`, `vault/Drafts/`, `vault/Logs/`.
- After writing the new file, you MUST delete the source file. If you don't, the orchestrator will reprocess it forever.

### General Rules
- NEVER skip audit logging for any action.
- NEVER execute external actions (send email, post social) — those require MCP tools from Silver tier.
- If an item's type is unrecognized, send it to Pending_Approval asking the human to classify it.
- If a file has no frontmatter, create frontmatter with type="unknown" and status="pending", then process normally.
- Always check DRY_RUN in `.env`. If DRY_RUN is true, log what WOULD happen but still move files through the workflow.

### Output
- Each item either in `vault/Done/` or `vault/Pending_Approval/`
- Source files deleted from `vault/In_Progress/local/`
- Dashboard.md updated
- Audit entries in `vault/Logs/`
