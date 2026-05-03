#!/usr/bin/env bash
# Daily Briefing — Run at 8 AM via cron
# crontab entry: 0 8 * * * /path/to/junior-huzair/scripts/cron/daily_briefing.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"

echo "[$(date)] Running daily briefing..."
claude -p "Use the /daily-briefing skill to generate today's daily briefing." \
  --allowedTools "Read,Write,Edit,Glob,Grep"

echo "[$(date)] Daily briefing complete."
