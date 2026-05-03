# Agent Skill Templates for AI Employees

## Skill File Format

Every skill lives at `.claude/skills/<name>/SKILL.md`:

```markdown
---
name: skill-name
description: What this skill does (one line)
---

# Skill: skill-name

## When to Use
[Triggers — when should this skill be invoked]

## Instructions
[Detailed step-by-step for Claude]

## Steps
1. [Numbered procedure]

## Rules
- [Safety constraints]
- [Business rules]

## Output
[What this skill produces — files, logs, status]
```

---

## Core Skills (Bronze — Every AI Employee Needs These)

### process-inbox

Processes all items in Needs_Action/. For each: read frontmatter, check Company_Handbook.md
rules, decide action (handle directly → Done, or create approval → Pending_Approval),
update Dashboard, log everything.

### create-plan

Creates structured Plan files from action items. Frontmatter + objective + checkbox steps +
approval section. Filename: `PLAN_<topic>_<timestamp>.md`. Only for multi-step tasks.

### update-dashboard

Counts items per folder, lists recent Done items, reads Business_Goals.md, checks for
overdue/stale items, rewrites Dashboard.md. Called after every processing cycle.

### triage-item

Classifies a single item: type, urgency, requires_approval. Routes to correct folder.
Updates frontmatter with classification. Never changes body content.

---

## Communication Skills (Silver)

### draft-email-reply

Reads email from Needs_Action, checks Company_Handbook.md for tone, drafts reply via
`draft_email` MCP tool, creates approval file. NEVER sends directly.

### generate-social-post

Reads Business_Goals.md + recent Done items, generates platform-appropriate content,
creates approval file. NEVER posts directly. Adapts tone per platform.

### process-approved

Reads approved file, determines action type from frontmatter, executes via MCP tool,
moves to Done. Handles failures by moving back to Needs_Action with error details.

### daily-briefing

Gathers vault stats + audit logs + Business_Goals.md. Writes briefing to
`vault/Briefings/YYYY-MM-DD_Daily_Briefing.md`. Flags overdue items and stale approvals.

---

## Business Skills (Gold)

### ceo-briefing

Weekly executive summary. Pulls financial data (if ERP integrated), vault stats,
bottleneck analysis, proactive suggestions. Uses template from skill directory.

### weekly-audit

Cross-references ERP data with vault records. Flags overdue invoices, orphaned records,
unused subscriptions. Read-only — flags issues, never auto-fixes.

### social-campaign

Creates coordinated posts for multiple platforms. One approval file per platform.
Adapts tone: LinkedIn=professional, Twitter=concise, Facebook=friendly, Instagram=visual.

### invoice-flow

End-to-end: search partner → create invoice → draft email → approval file.
NEVER posts invoice or sends email without approval.

### error-recovery

Scans audit logs for errors. Categorizes: transient (retry), auth (alert human),
logic (auto-fix if safe), data (quarantine). NEVER retries financial operations.

---

## Infrastructure Skills (Platinum)

### cloud-triage

Cloud-specific: drafts but never executes. Claims items via In_Progress/cloud/.
Writes summaries to Updates/ for Local agent.

### sync-vault

Runs `vault_sync.py`. Checks for new Updates, merges into Dashboard (if Local).
Reports sync status.

### health-check

Checks: PM2 processes, API connectivity, queue backlogs, disk space.
Returns: healthy / degraded / critical. Auto-recovers known issues.

---

## Custom Skill Template

When building a new skill for a specific business workflow:

```markdown
---
name: <business-action>
description: <one line: what it does>
---

# Skill: <business-action>

## When to Use
Invoke with `/<skill-name>` when <trigger condition>.

## Instructions

1. **Read context:**
   - vault/Company_Handbook.md for rules
   - vault/Business_Goals.md for priorities
   - Any domain-specific vault files

2. **Gather data:**
   - [What information to collect]
   - [Which MCP tools to call, if any]

3. **Process:**
   - [Business logic steps]
   - [Decision points]

4. **Output:**
   - [What to create: files, reports, approval requests]
   - [Where to write: which vault folder]

5. **Safety:**
   - Check DRY_RUN before external actions
   - Create approval file if action requires HITL
   - Log all actions via audit

## Rules
- [Business-specific constraints from Company_Handbook.md]
- [Safety rules — what to NEVER do]
- [Error handling — what to do when things fail]

## Output
- Files created in vault/<folder>/
- Audit log entries
- Dashboard updated (if applicable)
```

---

## Skill Naming Convention

```
<verb>-<noun>

Examples:
  process-inbox
  draft-email-reply
  generate-linkedin-post
  create-plan
  update-dashboard
  run-weekly-audit
  check-system-health
```

- Always lowercase
- Hyphens between words
- Verb first (action-oriented)
- Max 30 characters
