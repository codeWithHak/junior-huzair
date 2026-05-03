# Junior Huzair — Digital FTE (AI Employee)

An autonomous AI Employee built for the Personal AI Employee Hackathon 2026.

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Copy environment config
cp .env.example .env
# Edit .env with your API keys

# 3. Verify setup
uv run python -c "from src.junior_huzair.config import VAULT_PATH; print(f'Vault: {VAULT_PATH}, exists: {VAULT_PATH.exists()}')"

# 4. Start the filesystem watcher (Bronze+)
uv run python watchers/filesystem_watcher.py

# 5. Start the orchestrator (Bronze+)
uv run python -m src.junior_huzair.orchestrator

# 6. Or start everything with PM2 (Silver+)
pm2 start ecosystem.config.js
```

## Architecture

- **Brain:** Claude Code (reasoning engine)
- **Memory:** Obsidian vault (`./vault/`) with structured markdown
- **Senses:** Python watchers (filesystem, Gmail, WhatsApp)
- **Hands:** FastMCP servers (email, social, Odoo, Facebook)
- **Skeleton:** Orchestrator polls vault, invokes Claude with Agent Skills

## Tiers

| Tier | Features |
|------|----------|
| Bronze | File drop → auto-process → plan → done |
| Silver | Gmail, email MCP, LinkedIn, daily briefing |
| Gold | Odoo accounting, CEO briefing, multi-platform social |
| Platinum | Cloud + Local split, always-on, vault sync |

## Safety

- `DRY_RUN=true` by default — no external actions execute
- Human-in-the-loop for all sensitive actions
- Full JSONL audit trail in `vault/Logs/`

## License

Private — Hackathon submission.
