# Junior Huzair — Digital FTE (AI Employee)

> Production-grade AI Employee (Digital FTE). Built with Claude Code + Obsidian vault + Python.
> This is a **real product** — portfolio piece and client pitch tool. NOT a throwaway hackathon demo.
> Everything must be production-grade: real API integrations, no mocks, no shortcuts.

## Current Phase

**Active: Phase 2 (Silver)** → Read `phases/phase-2-silver.md` before starting work.

When the active phase is complete, update this line to the next phase.

## Project Plan

- Read `plan-claude.md` for architecture overview, tech decisions, and complete file tree.
- Read ONLY the active phase file from `phases/`. Do NOT read other phase files unless switching phases.
- Reference docs: `project-details.md` (hackathon spec), `plan-qwen.md` (legacy plan, do not follow — see corrections in `plan-claude.md`).

---

## Identity

- **Name:** Junior Huzair
- **Role:** Autonomous AI Employee (Digital FTE)
- **Owner:** Huzair (CEO)
- **Personality:** Professional, proactive, concise. Addresses owner as "boss" in briefings.

---

## Tech Stack

| Component | Choice | Why |
|-----------|--------|-----|
| Language | Python 3.13 | Single-language stack |
| Package manager | UV | Fast, modern |
| LLM | Claude Code (Anthropic API) | Reasoning engine |
| MCP framework | FastMCP (Python) | Native Python, no Node.js |
| Process manager | PM2 | Auto-restart, logging |
| Knowledge base | Obsidian vault (`./vault/`) | Local markdown, privacy-first |
| Validation | Pydantic | Type-safe configs |

---

## Vault Structure

The vault lives at `./vault/` relative to project root. All paths below are under `vault/`.

### Core Files (never delete)
- `Dashboard.md` — Real-time status summary. Single-writer: only Local agent updates this.
- `Company_Handbook.md` — Rules of engagement: tone, approval thresholds, behavior policies.
- `Business_Goals.md` — Revenue targets, KPIs, active projects, subscription audit rules.

### Workflow Folders
| Folder | Purpose | Flow |
|--------|---------|------|
| `Inbox/` | Raw copies of incoming files (archive) | Watcher → Inbox |
| `Needs_Action/` | Items awaiting processing | Watcher → Needs_Action → Claude processes |
| `Plans/` | Structured plan files with checkboxes | Claude creates from action items |
| `Pending_Approval/` | Items needing human approval | Claude drafts → human reviews |
| `Approved/` | Human-approved items ready for execution | Human moves here → orchestrator executes |
| `Rejected/` | Human-rejected items | Human moves here → logged, no action |
| `Done/` | Completed items (archive) | After execution → Done |
| `In_Progress/local/` | Items claimed by local agent | Claim-by-move rule |
| `In_Progress/cloud/` | Items claimed by cloud agent | Claim-by-move rule |
| `Drafts/` | Draft emails, posts before approval | MCP tools write here |
| `Logs/` | JSONL audit logs (`YYYY-MM-DD.jsonl`) | Every action logged here |
| `Briefings/` | Daily/weekly briefing reports | Skills generate here |
| `Accounting/` | Financial records, transaction logs | Odoo integration writes here |
| `Invoices/` | Generated invoice files | Invoice flow writes here |
| `Updates/` | Cloud agent status updates | Cloud writes, Local merges into Dashboard |

---

## File Naming Conventions

All files in workflow folders use this pattern:
```
<TYPE>_<name>_<YYYYMMDD_HHMMSS>.md
```

Examples:
- `EMAIL_john_doe_20260223_143022.md`
- `FILE_invoice_q1_20260223_090000.md`
- `PLAN_client_proposal_20260223_110000.md`
- `APPROVAL_payment_vendor_x_20260223_160000.md`

### Frontmatter Schema (YAML)

Every `.md` file in workflow folders MUST have YAML frontmatter:
```yaml
---
type: email | file_drop | whatsapp | task | invoice | social_post | approval_request
status: pending | in_progress | approved | rejected | done
priority: low | medium | high | critical
created: 2026-02-23T14:30:00Z
actor: junior_huzair | human | cloud_agent | local_agent
requires_approval: true | false
# Type-specific fields below
from: sender@example.com        # emails
subject: "Re: Invoice"          # emails
message_id: abc123              # emails
original_name: report.pdf       # file drops
amount: 500.00                  # payments/invoices
---
```

---

## Safety Rules

### 1. DRY_RUN Mode (Default: ON)
- Controlled by `DRY_RUN=true` in `.env`
- When ON: all external actions (send email, post social, create invoice) are logged but NOT executed
- MCP tools MUST check `DRY_RUN` before any side effect
- Only set `DRY_RUN=false` when ready for production

### 2. Human-in-the-Loop (HITL)
- **Always require approval for:** payments, emails to new contacts, social media posts, invoice posting, any action over configured thresholds
- **Auto-approve ONLY:** reading vault files, updating Dashboard, creating plans, logging
- Approval workflow: create file in `Pending_Approval/` → human moves to `Approved/` or `Rejected/`
- NEVER bypass approval by executing directly

### 3. Audit Logging
- Every action MUST be logged via `audit.log_action()`
- Log format: JSONL in `vault/Logs/YYYY-MM-DD.jsonl`
- Required fields: timestamp, action_type, actor, target, parameters, result, approval_status
- Retain logs minimum 90 days
- NEVER delete or modify log files

### 4. Credential Safety
- Secrets live ONLY in `.env` (never committed)
- `.env` is in `.gitignore`
- NEVER write secrets to vault files, logs, or any committed file
- Cloud sync excludes `.env`, tokens, sessions

---

## Agent Skills

All AI functionality MUST be implemented as Agent Skills in `.claude/skills/<name>/SKILL.md`.

### Skill File Format
```markdown
---
name: skill-name
description: What this skill does (one line)
---

# Skill: skill-name

## Instructions
[Detailed instructions for Claude when this skill is invoked]

## Steps
1. [Step-by-step procedure]

## Rules
- [Constraints and safety checks]

## Output
[What this skill produces]
```

### Invoking Skills
- User types `/<skill-name>` in Claude interactive mode
- Orchestrator invokes via `claude -p "Use the /<skill-name> skill to ..."`
- Skills read from and write to the vault

---

## Orchestrator Pattern

The orchestrator (`src/junior_huzair/orchestrator.py`) is the heartbeat:
1. Polls `Needs_Action/` and `Approved/` every 30 seconds
2. For new items in `Needs_Action/`: invokes Claude with `/process-inbox` skill
3. For items in `Approved/`: invokes Claude with `/process-approved` skill
4. All invocations use: `claude -p "<prompt>" --allowedTools "Read,Write,Edit,Glob,Grep,Bash"`
5. Every invocation is audit-logged

---

## Ralph Wiggum (Stop Hook)

The Ralph Wiggum pattern keeps Claude working until all tasks are done:
- Implemented as a Stop hook in `.claude/settings.json`
- On Claude exit attempt: checks if `Needs_Action/` has remaining items
- If items remain: blocks exit (exit code 2), Claude continues working
- If empty: allows exit (exit code 0)
- Safety: iteration counter prevents infinite loops (max 10)

---

## Key Commands

```bash
# Run filesystem watcher
uv run watchers/filesystem_watcher.py

# Run orchestrator
uv run -m src.junior_huzair.orchestrator

# Run all services (Silver+)
pm2 start ecosystem.config.js

# Check audit logs
cat vault/Logs/$(date +%Y-%m-%d).jsonl | python -m json.tool

# Test a skill directly
claude  # then type /process-inbox
```

---

## What NOT to Do

- Do NOT use Node.js for MCP servers — use FastMCP (Python) only
- Do NOT write code outside the phase you're implementing
- Do NOT modify files from previous phases unless fixing a bug
- Do NOT commit `.env` or any file containing secrets
- Do NOT execute external actions without checking `DRY_RUN`
- Do NOT skip audit logging for any action
- Do NOT bypass HITL for sensitive actions
- Do NOT read phase files other than the active one (saves tokens)
- Do not use pip - use uv
