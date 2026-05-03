# Junior Huzair — Implementation Plan (Overview)

> This is the slim overview. Full implementation details live in `phases/phase-*.md`.
> Core conventions and safety rules live in `CLAUDE.md`.

---

## Architecture Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM | Claude Code (Anthropic API) | Hackathon requirement, reasoning engine |
| MCP framework | FastMCP (Python) | Single-language stack, no Node.js MCP |
| Package manager | UV | Modern, fast, lockfile support |
| Process manager | PM2 | Auto-restart, log rotation, startup persistence |
| Knowledge base | Obsidian vault at `./vault/` | Local-first, markdown, privacy |
| Validation | Pydantic | Type-safe config, frontmatter validation |
| File watcher | watchdog (Python) | Native filesystem events |
| Orchestrator | Python polling + `claude -p` | Simple, debuggable, audit-friendly |
| Stop hook | Ralph Wiggum pattern | Keeps Claude iterating until tasks complete |
| AI features | Agent Skills (`.claude/skills/`) | Hackathon requirement at every tier |

---

## Tier Summary

| Tier | Phase | Skills | Key Deliverable |
|------|-------|--------|-----------------|
| Setup | 0 | 0 | Project scaffolding, vault, config, audit |
| Bronze | 1 | 4 | File drop → process → plan → done (full loop) |
| Silver | 2 | +4 (8) | Gmail, email MCP, LinkedIn, daily briefing |
| Gold | 3 | +5 (13) | Odoo accounting, CEO briefing, multi-platform social |
| Platinum | 4 | +3 (16) | Cloud+Local split, vault sync, always-on |

---

## Phase Summaries

### Phase 0: Environment Setup
UV project, git, vault directory structure, `.env`, `CLAUDE.md`, `config.py` (paths + DRY_RUN), `audit.py` (JSONL logging), `.claude/settings.json`. **No AI features yet.**
→ `phases/phase-0.md`

### Phase 1: Bronze — Foundation
4 Agent Skills (process-inbox, create-plan, update-dashboard, triage-item). Filesystem watcher on `Drop_Folder/`. Orchestrator polls vault and invokes Claude. Ralph Wiggum stop hook. **Demo: drop file → auto-processed → Done.**
→ `phases/phase-1-bronze.md`

### Phase 2: Silver — Functional Assistant
Gmail + WhatsApp watchers. Email MCP (FastMCP) + Social MCP (FastMCP). 4 new skills (draft-email-reply, generate-linkedin-post, process-approved, daily-briefing). PM2 ecosystem config. Cron for daily briefing. **Demo: email → draft reply → approve → send.**
→ `phases/phase-2-silver.md`

### Phase 3: Gold — Autonomous Employee
Odoo MCP (JSON-RPC, pure Python) + Facebook MCP. 5 new skills (ceo-briefing, weekly-audit, social-campaign, invoice-flow, error-recovery). Auditor subagent. Docker Compose for Odoo. Enhanced Ralph Wiggum. **Demo: CEO briefing with real accounting data.**
→ `phases/phase-3-gold.md`

### Phase 4: Platinum — Always-On Cloud + Local
Cloud/Local agent split. Git-based vault sync. Conflict resolver. 3 new skills (cloud-triage, sync-vault, health-check). Dockerfile + nginx + cloud setup. Health monitoring. **Demo: email arrives while offline → cloud drafts → local approves → sent.**
→ `phases/phase-4-platinum.md`

---

## Complete File Tree (All Phases)

```
junior-huzair/
├── .gitignore
├── .env                                      # Never committed
├── .env.example                              # Template (committed)
├── .python-version                           # "3.13"
├── pyproject.toml                            # UV project
├── CLAUDE.md                                 # Constitution (auto-loaded)
├── README.md
├── plan-claude.md                            # This file (overview)
├── ecosystem.config.js                       # PM2 config (Silver+)
├── docker-compose.yml                        # Odoo + Postgres (Gold+)
│
├── phases/                                   # Implementation specs
│   ├── phase-0.md                            # Environment setup
│   ├── phase-1-bronze.md                     # Foundation
│   ├── phase-2-silver.md                     # Functional assistant
│   ├── phase-3-gold.md                       # Autonomous employee
│   └── phase-4-platinum.md                   # Cloud + Local
│
├── .claude/
│   ├── settings.json                         # Hooks, permissions, MCP
│   ├── skills/                               # 16 Agent Skills total
│   │   ├── process-inbox/SKILL.md            # [Bronze] Process Needs_Action items
│   │   ├── create-plan/SKILL.md              # [Bronze] Create Plan.md from action
│   │   ├── update-dashboard/SKILL.md         # [Bronze] Update Dashboard.md status
│   │   ├── triage-item/SKILL.md              # [Bronze] Classify and route items
│   │   ├── draft-email-reply/SKILL.md        # [Silver] Draft email replies
│   │   ├── generate-linkedin-post/SKILL.md   # [Silver] Create LinkedIn content
│   │   ├── process-approved/SKILL.md         # [Silver] Execute approved actions
│   │   ├── daily-briefing/SKILL.md           # [Silver] Generate daily briefing
│   │   ├── ceo-briefing/                     # [Gold] Monday CEO Briefing
│   │   │   ├── SKILL.md
│   │   │   └── template.md
│   │   ├── weekly-audit/SKILL.md             # [Gold] Weekly accounting audit
│   │   ├── social-campaign/SKILL.md          # [Gold] Multi-platform social
│   │   ├── invoice-flow/SKILL.md             # [Gold] End-to-end invoicing
│   │   ├── error-recovery/SKILL.md           # [Gold] Diagnose + recover errors
│   │   ├── cloud-triage/SKILL.md             # [Platinum] Cloud-specific triage
│   │   ├── sync-vault/SKILL.md               # [Platinum] Vault sync operations
│   │   └── health-check/SKILL.md             # [Platinum] System health monitor
│   └── agents/
│       ├── auditor.md                        # [Gold] Financial auditor subagent
│       ├── cloud-agent.md                    # [Platinum] Cloud: draft-only
│       └── local-agent.md                    # [Platinum] Local: approve + execute
│
├── vault/                                    # Obsidian vault (knowledge base)
│   ├── Dashboard.md                          # Real-time status
│   ├── Company_Handbook.md                   # Rules of engagement
│   ├── Business_Goals.md                     # Revenue targets, KPIs
│   ├── Inbox/                                # Raw file archive
│   ├── Needs_Action/                         # Items awaiting processing
│   ├── Plans/                                # Structured plans
│   ├── Done/                                 # Completed items
│   ├── Pending_Approval/                     # Awaiting human approval
│   ├── Approved/                             # Human-approved, ready to execute
│   ├── Rejected/                             # Human-rejected
│   ├── Logs/                                 # JSONL audit logs
│   ├── Briefings/                            # Daily/weekly reports
│   ├── Accounting/                           # Financial records
│   ├── Invoices/                             # Generated invoices
│   ├── Drafts/                               # Draft emails/posts
│   ├── In_Progress/
│   │   ├── local/                            # Local agent claims
│   │   └── cloud/                            # Cloud agent claims
│   └── Updates/                              # Cloud → Local status updates
│
├── src/junior_huzair/                        # Core Python package
│   ├── __init__.py
│   ├── config.py                             # [Phase 0] Central config
│   ├── audit.py                              # [Phase 0] JSONL audit logging
│   ├── utils.py                              # [Phase 0] Shared utilities
│   ├── vault_ops.py                          # [Bronze] Vault file operations
│   └── orchestrator.py                       # [Bronze] Main polling loop
│
├── watchers/                                 # Event detection layer
│   ├── __init__.py
│   ├── base_watcher.py                       # [Bronze] Abstract base class
│   ├── filesystem_watcher.py                 # [Bronze] Watch Drop_Folder
│   ├── gmail_watcher.py                      # [Silver] Gmail API poller
│   └── whatsapp_watcher.py                   # [Silver] WhatsApp Web automation
│
├── mcp_servers/                              # FastMCP servers (Python)
│   ├── __init__.py
│   ├── email_server.py                       # [Silver] Send/draft emails
│   ├── social_server.py                      # [Silver] LinkedIn + Twitter
│   ├── odoo_server.py                        # [Gold] Odoo JSON-RPC
│   └── facebook_server.py                    # [Gold] Facebook + Instagram
│
├── scripts/
│   ├── hooks/
│   │   └── stop_hook.sh                      # [Bronze] Ralph Wiggum
│   ├── cron/
│   │   ├── daily_briefing.sh                 # [Silver] 8 AM daily
│   │   ├── weekly_ceo_briefing.sh            # [Gold] Sunday 10 PM
│   │   ├── vault_sync.sh                     # [Platinum] Every 5 min
│   │   └── health_check.sh                   # [Platinum] Every 1 min
│   └── health_monitor.py                     # [Platinum] Health + alerting
│
├── sync/                                     # [Platinum] Vault sync
│   ├── vault_sync.py                         # Git-based sync
│   └── conflict_resolver.py                  # Merge conflict handling
│
├── deploy/                                   # [Platinum] Cloud deployment
│   ├── cloud-setup.sh                        # VM provisioning
│   ├── nginx.conf                            # Reverse proxy
│   ├── Dockerfile                            # Container build
│   └── .env.cloud                            # Cloud env template
│
└── Drop_Folder/                              # User drops files here
```

---

## Key Corrections from plan-qwen.md

The original `plan-qwen.md` had critical issues. Do NOT follow it. Use this plan instead.

| Issue in plan-qwen.md | Fix in this plan |
|------------------------|------------------|
| No Agent Skills anywhere | 16 skills across all tiers (hackathon requirement) |
| MCP servers in Node.js | All MCP uses FastMCP (Python) — single language |
| Odoo MCP mixes Python + Node (broken) | Pure Python Odoo MCP via JSON-RPC |
| No WhatsApp watcher | Included in Silver tier |
| No Facebook/Instagram integration | Included in Gold tier |
| Ralph Wiggum as subprocess loop | Correct: Stop hook in `.claude/settings.json` |
| Orchestrator is a no-op (doesn't invoke Claude) | Uses `claude -p` to invoke Claude with skills |
| No CLAUDE.md | Full constitution file (auto-loaded every session) |
| No audit infrastructure | Centralized `audit.py` with JSONL in `vault/Logs/` |
| No PM2 config | `ecosystem.config.js` for all processes |
| No frontmatter schema | Standardized YAML frontmatter on all vault files |
| MCP config in wrong location | Registered in `.claude/settings.json` under `mcpServers` |

---

## Implementation Order

Build sequentially: Phase 0 → Phase 1 → Phase 2 → Phase 3 → Phase 4.

Each phase ONLY adds files — nothing from previous phases is rewritten (unless fixing bugs). When starting a phase, update the `Current Phase` line in `CLAUDE.md` so Claude loads the right phase file.

**Start with Phase 0 + Phase 1 together** — Phase 0 is scaffolding, Phase 1 is the first demo-able product.
