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

1. **Count items in each folder:** Use Glob to find `.md` files (excluding `.gitkeep`) in each folder. Count them.
   - `vault/Needs_Action/`
   - `vault/Pending_Approval/`
   - `vault/Approved/`
   - `vault/In_Progress/local/`
   - `vault/In_Progress/cloud/`
   - `vault/Plans/` (only count files with status: pending in frontmatter)
   - `vault/Done/` (count only today's items by checking file modification date)

2. **List recent Done items:** Read the 5 most recently modified files in `vault/Done/`. Extract their type and a short description from frontmatter.

3. **Read Business Goals:** Open `vault/Business_Goals.md` and extract current priorities and deadlines.

4. **Check for alerts:** Look for:
   - Items in Needs_Action older than 24 hours (overdue)
   - Items in Pending_Approval older than 48 hours (stale approvals)
   - Any error entries in today's audit log (`vault/Logs/YYYY-MM-DD.jsonl`)

5. **Rewrite Dashboard.md:** Use the Write tool to overwrite `vault/Dashboard.md` with this exact structure:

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

## Alerts
<List any overdue items, stale approvals, or errors. If none, write "No alerts.">

## Recent Activity (Today)
<Bulleted list of items completed today with timestamps. If none, write "No activity today.">

## Today's Priorities
<Based on Business_Goals.md and current queue>

## Weekly Progress
- Done this week: <count>
- Plans created: <count>
- Approvals pending: <count>
```

6. **Log the action:** audit log with action_type="dashboard_updated".

### File Rules (CRITICAL)
- This skill ONLY writes to `vault/Dashboard.md` and `vault/Logs/`.
- NEVER write to any other vault folder.
- NEVER create, move, or delete any files other than Dashboard.md.
- Use the Write tool to overwrite Dashboard.md completely — do not use Edit for partial updates.

### General Rules
- If a folder is empty, show count as 0, not "empty" or "none".
- Alerts section should highlight actionable items, not just stats.
- Keep the dashboard concise — no more than 60 lines.
- Always include frontmatter with last_updated and updated_by fields.

### Output
- Updated `vault/Dashboard.md`
- Audit log entry
