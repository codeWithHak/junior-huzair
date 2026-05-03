---
name: building-ai-employees
description: |
  Build autonomous AI employees (Digital FTEs) for any business using Claude Code, Obsidian vault,
  and Python. This skill should be used when users want to create personal or business AI assistants
  that monitor inputs, reason about actions, execute via MCP, and maintain human-in-the-loop safety.
  Covers architecture, vault workflows, watchers, orchestrators, MCP servers, Agent Skills, and deployment.
---

# Building AI Employees (Digital FTEs)

An AI employee is an autonomous agent that manages business affairs 24/7 using a file-based
state machine (Obsidian vault), Claude Code as the reasoning engine, Python watchers as sensors,
and FastMCP servers as action handlers.

## Before Implementation

| Source | Gather |
|--------|--------|
| **Conversation** | Business owner's domain, workflows, approval rules, integrations needed |
| **Skill References** | Architecture patterns from `references/` |
| **Existing Systems** | What APIs/tools the business already uses (CRM, ERP, email, social) |
| **User Guidelines** | Industry compliance requirements, data privacy rules |

Only ask the user for THEIR business requirements. Architecture expertise is in this skill.

---

## Clarifications (Ask the User)

Before building, gather these business-specific details:

| Question | Why It Matters |
|----------|---------------|
| What's the business domain? (e.g., consulting, e-commerce, agency) | Determines watchers, skills, and approval rules |
| Which external systems to integrate? (Gmail, Slack, Odoo, Stripe, etc.) | Determines MCP servers to build |
| What actions need human approval? (payments, emails, social posts) | Configures the HITL approval matrix |
| Who approves what? (CEO approves payments, manager approves emails) | Shapes Company_Handbook.md rules |
| What should the AI monitor? (email, WhatsApp, file drops, webhooks) | Determines which watchers to build |
| What recurring tasks exist? (daily briefing, weekly audit, invoicing) | Determines scheduled skills |
| Cloud 24/7 or local-only? | Determines if you need cloud/local split |

---

## Core Architecture

Every AI employee follows: **Perception → Reasoning → Action**

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ PERCEPTION   │ --> │ REASONING    │ --> │ ACTION       │
│ (Watchers)   │     │ (Claude Code │     │ (MCP Servers │
│ Python daemons│     │  + Vault)    │     │  + HITL)     │
└──────────────┘     └──────────────┘     └──────────────┘
```

**Watchers** detect events → create `.md` files in `vault/Needs_Action/`
**Orchestrator** polls the vault → invokes Claude with Agent Skills
**Claude** reads vault, reasons, creates plans/drafts/approval requests
**MCP Servers** execute external actions (send email, post social, create invoice)
**Human** approves/rejects by moving files between folders in Obsidian

---

## The Vault-as-State-Machine Pattern

**The folder hierarchy IS the workflow. Moving a file = state transition.**

No database. No API. Files are the truth. Folders are the states.

### Folder Structure (Universal)

```
vault/
├── Dashboard.md              # Live status board (single-writer)
├── Company_Handbook.md       # Rules: tone, thresholds, policies
├── Business_Goals.md         # KPIs, targets, active projects
├── Inbox/                    # Raw archive (backup copies)
├── Needs_Action/             # TO-DO tray (all new work enters here)
├── Plans/                    # Structured task plans with checkboxes
├── Pending_Approval/         # HITL gate (human must review)
├── Approved/                 # Human approved → ready to execute
├── Rejected/                 # Human rejected → no action taken
├── Done/                     # Completed items (archive)
├── In_Progress/local/        # Claimed by local agent
├── In_Progress/cloud/        # Claimed by cloud agent
├── Drafts/                   # Unsent emails/posts
├── Logs/                     # JSONL audit trail (YYYY-MM-DD.jsonl)
├── Briefings/                # Daily/weekly reports
├── Accounting/               # Financial records (if ERP integrated)
├── Invoices/                 # Generated invoices
└── Updates/                  # Cloud→Local messages (if multi-agent)
```

### File Format (Every .md in workflow folders)

```yaml
---
type: email | file_drop | whatsapp | task | invoice | social_post
status: pending | in_progress | approved | rejected | done
priority: low | medium | high | critical
created: 2026-02-23T14:30:00Z
actor: ai_employee | human | cloud_agent | local_agent
requires_approval: true | false
---

# Title

Body content here.
```

### File Naming Convention

```
<TYPE>_<name>_<YYYYMMDD_HHMMSS>.md
```

### Workflow Flow

```
Input (email/file/message)
  → Inbox/ (raw backup)
  → Needs_Action/ (triage)
  → [Simple?] → Done/
  → [Needs plan?] → Plans/ → execute → Done/
  → [Needs approval?] → Pending_Approval/
      → Approved/ → execute → Done/
      → Rejected/ → logged, no action
```

---

## Tech Stack (Recommended)

| Layer | Choice | Why |
|-------|--------|-----|
| Language | Python 3.13 | Single-language, no polyglot complexity |
| Package manager | UV | Fast, modern, manages Python versions |
| LLM | Claude Code | Reasoning engine with file tools |
| MCP framework | FastMCP (Python) | Native Python MCP servers |
| Process manager | PM2 | Auto-restart, startup persistence |
| Knowledge base | Obsidian vault | Free GUI for markdown, local-first |
| Validation | Pydantic | Type-safe config |
| File watching | watchdog | Native filesystem events |

---

## Component Build Guide

### 1. Config Module

Single source of truth for all paths and settings. Creates missing directories on import.

```python
# src/<project>/config.py
load_dotenv()
DRY_RUN = os.getenv('DRY_RUN', 'true').lower() == 'true'
VAULT_PATH = Path(os.getenv('VAULT_PATH', './vault')).resolve()
# Export all subdirectory paths...
# Auto-create missing dirs on import
```

See `references/architecture-patterns.md` for full config pattern.

### 2. Audit Logger

JSONL to `vault/Logs/YYYY-MM-DD.jsonl`. Every action must call `log_action()`.

Required fields: `timestamp, action_type, actor, target, parameters, result, approval_status`

### 3. Watchers

Inherit from `BaseWatcher`. Implement `check_for_updates()` and `create_action_file()`.

Common watchers: filesystem (Drop_Folder), Gmail API, WhatsApp (Playwright), webhooks, Slack.

See `references/component-patterns.md` for watcher templates.

### 4. Orchestrator

Polls `Needs_Action/` and `Approved/` every 30 seconds. Invokes Claude via:

```bash
claude -p "<prompt>" --allowedTools "Read,Write,Edit,Glob,Grep,Bash"
```

### 5. MCP Servers (FastMCP)

Every MCP tool MUST: check DRY_RUN, audit-log the action, handle errors gracefully.

```python
from fastmcp import FastMCP
mcp = FastMCP("Server Name")

@mcp.tool()
def send_email(to: str, subject: str, body: str) -> str:
    if DRY_RUN:
        return f"[DRY RUN] Would send to {to}"
    # Real action here...
```

Register in `.claude/settings.json` under `mcpServers`.

### 6. Agent Skills

All AI logic as `.claude/skills/<name>/SKILL.md`. Invoked with `/<name>` or via orchestrator.

See `references/skill-templates.md` for starter skill templates.

### 7. Ralph Wiggum Stop Hook

Keeps Claude working until all tasks are done. Register in `.claude/settings.json` hooks.Stop.

Exit code 2 = block exit (items remain). Exit code 0 = allow exit (done).

---

## Safety Patterns (Non-Negotiable)

### DRY_RUN (Default: ON)
Every external action gated by `DRY_RUN`. Log but don't execute until production-ready.

### Human-in-the-Loop (HITL)
| Auto-approve | Always require approval |
|-------------|------------------------|
| Read vault files | Payments (any amount) |
| Update Dashboard | Emails to new contacts |
| Create plans | Social media posts |
| Write logs | Invoice creation/posting |

### Audit Logging
Every action logged as JSONL. Immutable. Minimum 90-day retention.

### Credential Safety
Secrets only in `.env`. Never committed. Never synced to cloud.

---

## Phase-Based Build Order

Always build incrementally. Each phase produces a demo-able product.

| Phase | What | Skills |
|-------|------|--------|
| 0: Setup | UV project, vault structure, config, audit, CLAUDE.md | 0 |
| 1: Foundation | Watchers, orchestrator, core skills, stop hook | 4 |
| 2: Communication | Email/social MCP, Gmail watcher, briefings, PM2 | +4 |
| 3: Autonomy | ERP integration, CEO briefing, multi-platform social | +5 |
| 4: Distribution | Cloud/local split, vault sync, health monitoring | +3 |

Each phase ONLY adds files. Previous phases never rewritten.

---

## What Varies vs. What's Constant

### Constant (Reuse for every AI employee)
- Vault folder structure and file format
- Config module pattern (paths, DRY_RUN)
- Audit logging (JSONL format)
- HITL approval workflow (file-movement based)
- Orchestrator polling pattern
- BaseWatcher abstract class
- MCP server pattern (DRY_RUN check + audit)
- Agent Skill file format
- Ralph Wiggum stop hook
- Phase-based build progression

### Varies (Customize per business)
- Which watchers to build (Gmail? Slack? Jira? custom API?)
- Which MCP servers to deploy (Odoo? Stripe? HubSpot? Xero?)
- Agent Skill logic (domain-specific triage, processing rules)
- Company_Handbook.md (tone, approval thresholds, policies)
- Business_Goals.md (KPIs, targets, deadlines)
- Dashboard.md metrics (which numbers matter)
- HITL approval matrix (who approves what)

---

## Business Case

| Metric | Human FTE | Digital FTE |
|--------|-----------|-------------|
| Availability | 40 hrs/week | 168 hrs/week (24/7) |
| Monthly cost | $4,000-8,000+ | $500-2,000 |
| Ramp-up time | 3-6 months | Instant (via SKILL.md) |
| Cost per task | ~$3.00-6.00 | ~$0.25-0.50 |
| Annual hours | ~2,000 | ~8,760 |

**85-90% cost reduction per task** — usually the threshold where a CEO approves without debate.

---

## Reference Files

| File | When to Read |
|------|--------------|
| `references/architecture-patterns.md` | Full config.py, audit.py, utils.py code patterns |
| `references/component-patterns.md` | Watcher, orchestrator, MCP server, stop hook templates |
| `references/skill-templates.md` | Starter SKILL.md templates for common use cases |
| `references/customization-guide.md` | How to adapt for different businesses and workflows |
| `references/deployment-patterns.md` | PM2, Docker, cloud/local split, vault sync |
