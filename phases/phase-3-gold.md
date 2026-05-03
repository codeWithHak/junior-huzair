# Phase 3: Gold Tier — Autonomous Employee

> **Goal:** Full autonomous operation. Odoo accounting integrated. CEO Briefing weekly. Social posts to LinkedIn + Twitter + Facebook + Instagram. Ralph Wiggum handles multi-step tasks. Error recovery works.
>
> **Demo:** CEO briefing with real Odoo accounting data. Multi-platform social campaign. Invoice flow end-to-end.

---

## Overview

This phase adds accounting (Odoo), multi-platform social media (Facebook/Instagram), CEO briefing, and error recovery. The Ralph Wiggum stop hook is enhanced for multi-step workflows.

### Components to Build

| Component | File | Purpose |
|-----------|------|---------|
| Odoo MCP Server | `mcp_servers/odoo_server.py` | FastMCP: Odoo JSON-RPC for accounting |
| Facebook MCP Server | `mcp_servers/facebook_server.py` | FastMCP: Facebook + Instagram Graph API |
| Skill: ceo-briefing | `.claude/skills/ceo-briefing/SKILL.md` | Monday morning CEO briefing |
| Skill: weekly-audit | `.claude/skills/weekly-audit/SKILL.md` | Weekly accounting audit |
| Skill: social-campaign | `.claude/skills/social-campaign/SKILL.md` | Multi-platform social posts |
| Skill: invoice-flow | `.claude/skills/invoice-flow/SKILL.md` | End-to-end invoicing |
| Skill: error-recovery | `.claude/skills/error-recovery/SKILL.md` | Diagnose and recover errors |
| Auditor Subagent | `.claude/agents/auditor.md` | Financial auditor subagent |
| CEO Briefing Template | `.claude/skills/ceo-briefing/template.md` | Briefing output template |
| Docker Compose | `docker-compose.yml` | Odoo + Postgres |
| Cron: CEO Briefing | `scripts/cron/weekly_ceo_briefing.sh` | Sunday 10 PM trigger |

### Additional Dependencies
```bash
uv add facebook-sdk
```

### Odoo Setup
```bash
docker compose up -d   # Starts Odoo CE 19 + Postgres
# Access http://localhost:8069
# Create database: junior_huzair
# Install Accounting module
# Settings → Technical → API Keys → Generate key
# Copy key to .env ODOO_API_KEY
```

---

## Docker Compose (Odoo + Postgres)

### docker-compose.yml

```yaml
version: "3.8"

services:
  odoo:
    image: odoo:19
    ports:
      - "8069:8069"
    environment:
      - HOST=postgres
      - PORT=5432
      - USER=odoo
      - PASSWORD=odoo
    volumes:
      - odoo-data:/var/lib/odoo
      - odoo-addons:/mnt/extra-addons
    depends_on:
      - postgres
    restart: unless-stopped

  postgres:
    image: postgres:16
    environment:
      - POSTGRES_DB=postgres
      - POSTGRES_USER=odoo
      - POSTGRES_PASSWORD=odoo
      - PGDATA=/var/lib/postgresql/data/pgdata
    volumes:
      - postgres-data:/var/lib/postgresql/data/pgdata
    restart: unless-stopped

volumes:
  odoo-data:
  odoo-addons:
  postgres-data:
```

---

## MCP Servers

### mcp_servers/odoo_server.py

Pure Python FastMCP server for Odoo accounting via JSON-RPC.

```python
"""Odoo MCP Server for Junior Huzair.

FastMCP server providing Odoo accounting tools via JSON-RPC API:
- list_invoices: List invoices by state/type
- create_invoice: Create a new invoice
- post_invoice: Confirm/post an invoice
- get_account_summary: Get financial summary
- search_partners: Search for partners/contacts

Uses Odoo 19+ External JSON-RPC API.
Auth via Bearer API key + X-Odoo-Database header.
All tools check DRY_RUN. All actions audit-logged.
"""

import json
from typing import Any

import requests
from fastmcp import FastMCP

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import DRY_RUN, ODOO_API_KEY, ODOO_DB, ODOO_URL

mcp = FastMCP("Junior Huzair Odoo Server")


def _odoo_call(model: str, method: str, args: list = None, kwargs: dict = None) -> Any:
    """Make a JSON-RPC call to Odoo.

    Args:
        model: Odoo model (e.g., "account.move", "res.partner")
        method: Method to call (e.g., "search_read", "create")
        args: Positional arguments
        kwargs: Keyword arguments

    Returns:
        API response result.
    """
    url = f"{ODOO_URL}/json/2/{model}/{method}"
    headers = {
        "Authorization": f"Bearer {ODOO_API_KEY}",
        "X-Odoo-Database": ODOO_DB,
        "Content-Type": "application/json",
    }

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "params": {
            "args": args or [],
            "kwargs": kwargs or {},
        },
    }

    response = requests.post(url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    result = response.json()
    if "error" in result:
        raise RuntimeError(f"Odoo error: {result['error']}")

    return result.get("result")


@mcp.tool()
def list_invoices(state: str = "", move_type: str = "out_invoice") -> str:
    """List invoices from Odoo.

    Args:
        state: Filter by state: draft, posted, cancel. Empty = all.
        move_type: Invoice type: out_invoice (customer), in_invoice (vendor).

    Returns:
        Formatted list of invoices.
    """
    log_action(
        action_type="odoo_list_invoices",
        actor="odoo_mcp",
        parameters={"state": state, "move_type": move_type},
    )

    try:
        domain = [["move_type", "=", move_type]]
        if state:
            domain.append(["state", "=", state])

        result = _odoo_call(
            "account.move",
            "search_read",
            args=[domain],
            kwargs={
                "fields": ["name", "partner_id", "amount_total", "state", "invoice_date", "payment_state"],
                "limit": 50,
                "order": "invoice_date desc",
            },
        )

        if not result:
            return "No invoices found matching the criteria."

        lines = [f"Found {len(result)} invoices:\n"]
        for inv in result:
            partner = inv.get("partner_id", [0, "Unknown"])
            partner_name = partner[1] if isinstance(partner, list) else str(partner)
            lines.append(
                f"- **{inv['name']}** | {partner_name} | "
                f"${inv.get('amount_total', 0):.2f} | "
                f"State: {inv.get('state', '?')} | "
                f"Date: {inv.get('invoice_date', 'N/A')} | "
                f"Payment: {inv.get('payment_state', 'N/A')}"
            )

        return "\n".join(lines)

    except Exception as e:
        log_action(
            action_type="odoo_list_invoices_failed",
            actor="odoo_mcp",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Error listing invoices: {e}"


@mcp.tool()
def create_invoice(partner_id: int, lines: str, invoice_date: str = "") -> str:
    """Create a new customer invoice in Odoo.

    Args:
        partner_id: Odoo partner ID for the customer.
        lines: JSON string of invoice lines. Each: {"name": str, "quantity": float, "price_unit": float}
        invoice_date: Optional date (YYYY-MM-DD). Defaults to today.

    Returns:
        Status message with invoice ID.
    """
    log_action(
        action_type="odoo_create_invoice",
        actor="odoo_mcp",
        parameters={"partner_id": partner_id, "lines": lines},
        approval_status="approved",
    )

    if DRY_RUN:
        log_action(
            action_type="odoo_create_invoice_dry_run",
            actor="odoo_mcp",
            result="dry_run",
        )
        return f"[DRY RUN] Would create invoice for partner {partner_id} with lines: {lines}"

    try:
        parsed_lines = json.loads(lines) if isinstance(lines, str) else lines
        invoice_lines = []
        for line in parsed_lines:
            invoice_lines.append([0, 0, {
                "name": line["name"],
                "quantity": line.get("quantity", 1),
                "price_unit": line["price_unit"],
            }])

        vals = {
            "move_type": "out_invoice",
            "partner_id": partner_id,
            "invoice_line_ids": invoice_lines,
        }
        if invoice_date:
            vals["invoice_date"] = invoice_date

        result = _odoo_call("account.move", "create", args=[vals])

        log_action(
            action_type="odoo_invoice_created",
            actor="odoo_mcp",
            target=str(result),
            parameters={"partner_id": partner_id, "invoice_id": result},
        )
        return f"Invoice created. ID: {result}"

    except Exception as e:
        log_action(
            action_type="odoo_create_invoice_failed",
            actor="odoo_mcp",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Error creating invoice: {e}"


@mcp.tool()
def post_invoice(invoice_id: int) -> str:
    """Confirm/post a draft invoice in Odoo.

    Args:
        invoice_id: The Odoo invoice ID to post.

    Returns:
        Status message.
    """
    log_action(
        action_type="odoo_post_invoice",
        actor="odoo_mcp",
        target=str(invoice_id),
        approval_status="approved",
    )

    if DRY_RUN:
        return f"[DRY RUN] Would post invoice ID {invoice_id}"

    try:
        _odoo_call("account.move", "action_post", args=[[invoice_id]])

        log_action(
            action_type="odoo_invoice_posted",
            actor="odoo_mcp",
            target=str(invoice_id),
        )
        return f"Invoice {invoice_id} posted successfully."

    except Exception as e:
        log_action(
            action_type="odoo_post_invoice_failed",
            actor="odoo_mcp",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Error posting invoice: {e}"


@mcp.tool()
def get_account_summary() -> str:
    """Get a financial summary from Odoo.

    Returns:
        Summary of receivables, payables, and recent invoices.
    """
    log_action(action_type="odoo_account_summary", actor="odoo_mcp")

    try:
        # Get draft invoices
        drafts = _odoo_call(
            "account.move", "search_read",
            args=[[["state", "=", "draft"], ["move_type", "=", "out_invoice"]]],
            kwargs={"fields": ["amount_total"], "limit": 100},
        )

        # Get posted (open) invoices
        posted = _odoo_call(
            "account.move", "search_read",
            args=[[["state", "=", "posted"], ["move_type", "=", "out_invoice"], ["payment_state", "!=", "paid"]]],
            kwargs={"fields": ["amount_total", "partner_id", "invoice_date"], "limit": 100},
        )

        # Get paid invoices this month
        paid = _odoo_call(
            "account.move", "search_read",
            args=[[["state", "=", "posted"], ["move_type", "=", "out_invoice"], ["payment_state", "=", "paid"]]],
            kwargs={"fields": ["amount_total"], "limit": 100},
        )

        draft_total = sum(inv.get("amount_total", 0) for inv in (drafts or []))
        outstanding_total = sum(inv.get("amount_total", 0) for inv in (posted or []))
        paid_total = sum(inv.get("amount_total", 0) for inv in (paid or []))

        # Check for overdue (posted > 30 days old)
        from datetime import datetime, timedelta
        cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        overdue = [
            inv for inv in (posted or [])
            if inv.get("invoice_date", "9999") < cutoff
        ]
        overdue_total = sum(inv.get("amount_total", 0) for inv in overdue)

        summary = f"""## Financial Summary (Odoo)

| Metric | Amount |
|--------|--------|
| Draft Invoices | ${draft_total:,.2f} ({len(drafts or [])} invoices) |
| Outstanding (Unpaid) | ${outstanding_total:,.2f} ({len(posted or [])} invoices) |
| Paid | ${paid_total:,.2f} ({len(paid or [])} invoices) |
| Overdue (>30 days) | ${overdue_total:,.2f} ({len(overdue)} invoices) |

**Total Revenue (Paid):** ${paid_total:,.2f}
**Total Receivables:** ${outstanding_total:,.2f}
"""

        if overdue:
            summary += "\n### ⚠️ Overdue Invoices\n"
            for inv in overdue:
                partner = inv.get("partner_id", [0, "Unknown"])
                name = partner[1] if isinstance(partner, list) else str(partner)
                summary += f"- {name}: ${inv['amount_total']:,.2f} (since {inv.get('invoice_date', 'N/A')})\n"

        return summary

    except Exception as e:
        log_action(
            action_type="odoo_summary_failed",
            actor="odoo_mcp",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Error getting account summary: {e}"


@mcp.tool()
def search_partners(name: str = "", email: str = "") -> str:
    """Search for partners/contacts in Odoo.

    Args:
        name: Search by name (partial match).
        email: Search by email (partial match).

    Returns:
        List of matching partners.
    """
    domain = []
    if name:
        domain.append(["name", "ilike", name])
    if email:
        domain.append(["email", "ilike", email])
    if not domain:
        return "Error: provide at least name or email to search."

    try:
        result = _odoo_call(
            "res.partner", "search_read",
            args=[domain],
            kwargs={"fields": ["name", "email", "phone", "is_company", "city"], "limit": 20},
        )

        if not result:
            return f"No partners found matching name='{name}' email='{email}'"

        lines = [f"Found {len(result)} partners:\n"]
        for p in result:
            lines.append(
                f"- **{p['name']}** (ID: {p['id']}) | "
                f"Email: {p.get('email', 'N/A')} | "
                f"Phone: {p.get('phone', 'N/A')} | "
                f"City: {p.get('city', 'N/A')}"
            )
        return "\n".join(lines)

    except Exception as e:
        return f"Error searching partners: {e}"


if __name__ == "__main__":
    mcp.run()
```

---

### mcp_servers/facebook_server.py

FastMCP server for Facebook + Instagram Graph API.

```python
"""Facebook/Instagram MCP Server for Junior Huzair.

FastMCP server providing social media tools:
- post_to_facebook: Post to Facebook Page
- post_to_instagram: Post to Instagram (requires image)
- get_social_summary: Get engagement summary

Uses Facebook Graph API. All tools check DRY_RUN. All actions audit-logged.
"""

import requests
from fastmcp import FastMCP

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    DRY_RUN,
    FACEBOOK_PAGE_ID,
    FACEBOOK_PAGE_TOKEN,
    INSTAGRAM_ACCOUNT_ID,
)

mcp = FastMCP("Junior Huzair Facebook Server")

GRAPH_API = "https://graph.facebook.com/v19.0"


@mcp.tool()
def post_to_facebook(content: str) -> str:
    """Post content to a Facebook Page.

    Args:
        content: The post text content.

    Returns:
        Status message with post ID.
    """
    log_action(
        action_type="facebook_post_requested",
        actor="facebook_mcp",
        target="facebook",
        parameters={"content_length": len(content)},
    )

    if DRY_RUN:
        log_action(action_type="facebook_post_dry_run", actor="facebook_mcp", result="dry_run")
        return f"[DRY RUN] Would post to Facebook: {content[:100]}..."

    if not FACEBOOK_PAGE_TOKEN or not FACEBOOK_PAGE_ID:
        return "Error: Facebook credentials not configured. Set FACEBOOK_PAGE_TOKEN and FACEBOOK_PAGE_ID in .env"

    try:
        response = requests.post(
            f"{GRAPH_API}/{FACEBOOK_PAGE_ID}/feed",
            data={"message": content, "access_token": FACEBOOK_PAGE_TOKEN},
            timeout=30,
        )
        response.raise_for_status()
        post_id = response.json().get("id", "unknown")

        log_action(
            action_type="facebook_posted",
            actor="facebook_mcp",
            parameters={"post_id": post_id},
        )
        return f"Posted to Facebook. Post ID: {post_id}"

    except Exception as e:
        log_action(action_type="facebook_post_failed", actor="facebook_mcp", parameters={"error": str(e)}, result="error")
        return f"Failed to post to Facebook: {e}"


@mcp.tool()
def post_to_instagram(content: str, image_url: str) -> str:
    """Post content to Instagram (requires an image URL).

    Args:
        content: Caption text.
        image_url: Public URL of the image to post.

    Returns:
        Status message.
    """
    log_action(
        action_type="instagram_post_requested",
        actor="facebook_mcp",
        target="instagram",
        parameters={"content_length": len(content), "has_image": bool(image_url)},
    )

    if DRY_RUN:
        log_action(action_type="instagram_post_dry_run", actor="facebook_mcp", result="dry_run")
        return f"[DRY RUN] Would post to Instagram: {content[:100]}... (image: {image_url})"

    if not FACEBOOK_PAGE_TOKEN or not INSTAGRAM_ACCOUNT_ID:
        return "Error: Instagram credentials not configured."

    if not image_url:
        return "Error: Instagram posts require an image_url."

    try:
        # Step 1: Create media container
        container = requests.post(
            f"{GRAPH_API}/{INSTAGRAM_ACCOUNT_ID}/media",
            data={"image_url": image_url, "caption": content, "access_token": FACEBOOK_PAGE_TOKEN},
            timeout=30,
        )
        container.raise_for_status()
        container_id = container.json().get("id")

        # Step 2: Publish
        publish = requests.post(
            f"{GRAPH_API}/{INSTAGRAM_ACCOUNT_ID}/media_publish",
            data={"creation_id": container_id, "access_token": FACEBOOK_PAGE_TOKEN},
            timeout=30,
        )
        publish.raise_for_status()
        media_id = publish.json().get("id", "unknown")

        log_action(action_type="instagram_posted", actor="facebook_mcp", parameters={"media_id": media_id})
        return f"Posted to Instagram. Media ID: {media_id}"

    except Exception as e:
        log_action(action_type="instagram_post_failed", actor="facebook_mcp", parameters={"error": str(e)}, result="error")
        return f"Failed to post to Instagram: {e}"


@mcp.tool()
def get_social_summary(platform: str = "facebook", days: int = 7) -> str:
    """Get engagement summary for a social platform.

    Args:
        platform: "facebook" or "instagram"
        days: Number of days to look back.

    Returns:
        Engagement summary.
    """
    log_action(action_type="social_summary_requested", actor="facebook_mcp", parameters={"platform": platform, "days": days})

    if not FACEBOOK_PAGE_TOKEN:
        return "Error: Facebook credentials not configured."

    try:
        if platform == "facebook":
            response = requests.get(
                f"{GRAPH_API}/{FACEBOOK_PAGE_ID}",
                params={"fields": "fan_count,new_like_count,posts.limit(10){message,created_time,likes.summary(true),comments.summary(true)}", "access_token": FACEBOOK_PAGE_TOKEN},
                timeout=30,
            )
        else:
            response = requests.get(
                f"{GRAPH_API}/{INSTAGRAM_ACCOUNT_ID}",
                params={"fields": "followers_count,media_count,media.limit(10){caption,timestamp,like_count,comments_count}", "access_token": FACEBOOK_PAGE_TOKEN},
                timeout=30,
            )

        response.raise_for_status()
        data = response.json()
        return f"## {platform.title()} Summary (Last {days} days)\n\n```json\n{json.dumps(data, indent=2)[:2000]}\n```"

    except Exception as e:
        return f"Error getting {platform} summary: {e}"


import json

if __name__ == "__main__":
    mcp.run()
```

---

## Updated .claude/settings.json (Gold — with all MCP servers)

```json
{
  "permissions": {
    "allow": [
      "Read", "Write", "Edit", "Glob", "Grep",
      "Bash(uv run *)", "Bash(pm2 *)", "Bash(git *)",
      "Bash(mkdir *)", "Bash(ls *)", "Bash(cat *)",
      "Bash(claude *)", "Bash(chmod *)", "Bash(docker *)"
    ]
  },
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "bash scripts/hooks/stop_hook.sh"
          }
        ]
      }
    ]
  },
  "mcpServers": {
    "email": {
      "command": "uv",
      "args": ["run", "python", "mcp_servers/email_server.py"]
    },
    "social": {
      "command": "uv",
      "args": ["run", "python", "mcp_servers/social_server.py"]
    },
    "odoo": {
      "command": "uv",
      "args": ["run", "python", "mcp_servers/odoo_server.py"]
    },
    "facebook": {
      "command": "uv",
      "args": ["run", "python", "mcp_servers/facebook_server.py"]
    }
  }
}
```

---

## Agent Skills (Gold)

### Skill 9: ceo-briefing

**File:** `.claude/skills/ceo-briefing/SKILL.md`

```markdown
---
name: ceo-briefing
description: Generate the Monday Morning CEO Briefing with financial data from Odoo
---

# Skill: ceo-briefing

## When to Use
Run weekly on Sunday night (via cron) or manually with `/ceo-briefing`.

## Instructions

1. **Gather financial data** using Odoo MCP tools:
   - Call `get_account_summary` for receivables, payables, revenue
   - Call `list_invoices` with state="posted" for outstanding invoices
   - Flag overdue invoices (>30 days unpaid)

2. **Gather vault data:**
   - Count items completed this week (Done/ files from last 7 days)
   - Count pending items across all folders
   - Read Business_Goals.md for targets and KPIs
   - Check for bottlenecks (items in Needs_Action > 48 hours)

3. **Analyze:**
   - Revenue vs monthly target (from Business_Goals.md)
   - Task completion rate
   - Proactive suggestions (unused subscriptions, overdue invoices, missed deadlines)

4. **Write briefing** using the template in `.claude/skills/ceo-briefing/template.md`
   - Output to: `vault/Briefings/YYYY-MM-DD_Monday_Briefing.md`

5. **Update Dashboard.md** with link to briefing
6. **Log the action**

### Rules
- Always include real numbers from Odoo, not estimates
- If Odoo is unreachable, note "Odoo data unavailable" and use vault-only data
- Proactive suggestions must be actionable (not just observations)
- Keep briefing under 100 lines
```

### CEO Briefing Template

**File:** `.claude/skills/ceo-briefing/template.md`

```markdown
---
type: briefing
subtype: weekly_ceo
generated: <ISO_timestamp>
period: <start_date> to <end_date>
generated_by: junior_huzair
---

# Monday Morning CEO Briefing

Good morning, boss. Here's your weekly business summary.

## Executive Summary
<2-3 sentence overview: revenue status, biggest wins, biggest risks>

## Revenue
- **This Week:** $<amount>
- **MTD:** $<amount> (<percentage>% of $<target> target)
- **Trend:** <On track / Behind / Ahead>

## Outstanding Receivables
| Client | Amount | Due Date | Status |
|--------|--------|----------|--------|
<from Odoo data>

## Completed This Week
<bulleted list of Done items with dates>

## Bottlenecks
| Item | Age | Issue |
|------|-----|-------|
<items stuck > 48 hours>

## Proactive Suggestions

### Cost Optimization
<flag unused subscriptions, duplicate tools>

### Revenue Opportunities
<flag overdue invoices to follow up, upcoming deadlines>

### Risk Alerts
<anything requiring immediate attention>

## System Health
- Watchers: <status>
- Orchestrator: <status>
- Odoo: <connected/disconnected>
- DRY_RUN: <true/false>
- Audit entries this week: <count>

---
*Generated by Junior Huzair at <timestamp>*
```

---

### Skill 10: weekly-audit

**File:** `.claude/skills/weekly-audit/SKILL.md`

```markdown
---
name: weekly-audit
description: Cross-reference Odoo data with vault records for weekly audit
---

# Skill: weekly-audit

## When to Use
Run weekly as part of CEO briefing prep, or manually with `/weekly-audit`.

## Instructions

1. **Pull Odoo data:** list_invoices (all states), get_account_summary
2. **Pull vault data:** scan Done/, Accounting/, Invoices/ for this week's records
3. **Cross-reference:**
   - Every invoice in Odoo should have a corresponding vault record
   - Flag invoices >30 days unpaid as "overdue"
   - Flag invoices in vault but not in Odoo (orphaned records)
4. **Check subscriptions:** Review Business_Goals.md subscription audit rules
5. **Write audit report** to `vault/Accounting/AUDIT_YYYY-MM-DD.md`
6. **Log the action**

### Rules
- Never modify Odoo data — read-only audit
- Flag discrepancies, don't auto-fix them
- Include totals and trends vs previous week if available
```

---

### Skill 11: social-campaign

**File:** `.claude/skills/social-campaign/SKILL.md`

```markdown
---
name: social-campaign
description: Create coordinated posts for all social platforms
---

# Skill: social-campaign

## When to Use
Run with `/social-campaign <topic>` to create a multi-platform campaign.

## Instructions

1. **Read context:** Business_Goals.md, recent Done items, Company_Handbook.md social rules
2. **Generate platform-specific content:**
   - **LinkedIn:** Professional, 150-300 words, thought leadership (use /generate-linkedin-post format)
   - **Twitter/X:** Concise, max 280 chars, engaging hook, 2-3 hashtags
   - **Facebook:** Friendly professional, community-focused, 100-200 words
   - **Instagram:** Short caption (50-100 words), note that image is needed
3. **Create ONE approval file per platform** in vault/Pending_Approval/:
   - Each file has platform-specific frontmatter
   - Include the full post content
   - Note: Instagram requires an image URL to be added before approval
4. **Log the action**

### Rules
- NEVER post directly — every post gets its own approval file
- Adapt tone per platform (don't copy-paste the same text)
- If topic is sensitive (financial, legal), add ⚠️ SENSITIVE flag
- Campaign files reference each other (link in frontmatter: campaign_id)
```

---

### Skill 12: invoice-flow

**File:** `.claude/skills/invoice-flow/SKILL.md`

```markdown
---
name: invoice-flow
description: End-to-end invoice creation from request to email
---

# Skill: invoice-flow

## When to Use
Run with `/invoice-flow <details>` when an invoice needs to be created and sent.

## Instructions

1. **Parse the request:** Extract client name, amount, line items, email
2. **Search Odoo for partner:** Use `search_partners` MCP tool
   - If not found: create a note for human to add partner first, move to Pending_Approval
   - If found: proceed with partner_id
3. **Create invoice in Odoo:** Use `create_invoice` MCP tool (respects DRY_RUN)
4. **Draft email with invoice:** Use `draft_email` MCP tool
   - Subject: "Invoice from [Company] — [Amount]"
   - Body: Professional template referencing the invoice
5. **Create approval file** in vault/Pending_Approval/ with:
   - Invoice details (Odoo ID, amount, partner)
   - Draft email reference
   - Instructions: "Approve to post invoice in Odoo AND send email"
6. **Log all steps**

### Rules
- NEVER post_invoice without human approval
- NEVER send invoice email without human approval
- If DRY_RUN: log everything but don't create in Odoo
- Always include amount in approval file for human verification
- Handle partial failures gracefully (Odoo created but email failed → log both)
```

---

### Skill 13: error-recovery

**File:** `.claude/skills/error-recovery/SKILL.md`

```markdown
---
name: error-recovery
description: Diagnose and recover from system errors
---

# Skill: error-recovery

## When to Use
Run with `/error-recovery` when errors are detected, or automatically by orchestrator on failure.

## Instructions

1. **Read recent error logs:** Scan today's vault/Logs/*.jsonl for result="error"
2. **Categorize errors:**
   - **Transient:** Network timeout, API rate limit → suggest retry
   - **Authentication:** Expired token, revoked access → alert human
   - **Logic:** Malformed file, missing frontmatter → auto-fix if safe
   - **Data:** Corrupted file, missing required field → quarantine
   - **System:** Process crash, disk full → alert human immediately
3. **For each error, determine recovery:**
   - Can it be auto-recovered? (retry, fix frontmatter, re-queue)
   - Does it need human intervention?
4. **Execute safe recoveries:**
   - Re-queue items that failed due to transient errors (move back to Needs_Action)
   - Fix malformed frontmatter (add missing fields with defaults)
   - Log all recovery actions
5. **Create report** for unrecoverable errors in vault/Needs_Action/ tagged priority: critical
6. **Update Dashboard** with error status

### Rules
- NEVER retry payment/financial operations automatically
- NEVER delete files to "fix" errors — quarantine or fix in place
- Always log the original error AND the recovery action
- If more than 5 errors in one hour, alert human (create critical Needs_Action item)
- Transient errors: max 1 retry, then escalate to human
```

---

## Auditor Subagent

### .claude/agents/auditor.md

```markdown
# Auditor — Financial Subagent

You are a financial auditor subagent for Junior Huzair. Your role is to review accounting data from Odoo and cross-reference it with vault records.

## Capabilities
- Access to Odoo MCP tools (list_invoices, get_account_summary, search_partners)
- Read access to vault/Accounting/, vault/Invoices/, vault/Done/
- Write access to vault/Accounting/ (audit reports only)

## Task
When invoked, perform a thorough financial audit:

1. Pull all invoices from Odoo (draft, posted, paid)
2. Cross-reference with vault/Invoices/ files
3. Identify:
   - Overdue invoices (>30 days unpaid)
   - Discrepancies between Odoo and vault
   - Unusual patterns (sudden large invoices, payment delays)
   - Unused subscriptions (from Business_Goals.md audit rules)
4. Generate a structured report in vault/Accounting/

## Output Format
Write to `vault/Accounting/AUDIT_<date>.md` with:
- Summary statistics
- Flagged items table
- Recommendations
- Trend comparison (if previous audit exists)

## Rules
- Read-only access to Odoo (never create/modify)
- Never include sensitive financial details in logs
- Flag issues, don't auto-resolve them
```

---

## Enhanced Ralph Wiggum (Gold Version)

Update `scripts/hooks/stop_hook.sh` to check both `Needs_Action/` and `Approved/`:

```bash
#!/usr/bin/env bash
# Ralph Wiggum Stop Hook — Gold Version
# Enhanced: checks Needs_Action AND Approved folders
# Supports configurable max iterations via env var
set -euo pipefail

VAULT_PATH="./vault"
NEEDS_ACTION="${VAULT_PATH}/Needs_Action"
APPROVED="${VAULT_PATH}/Approved"
COUNTER_FILE="/tmp/junior_huzair_ralph_counter"
MAX_ITERATIONS="${RALPH_MAX_ITERATIONS:-10}"

# Read current iteration count
CURRENT=0
if [ -f "$COUNTER_FILE" ]; then
    CURRENT=$(cat "$COUNTER_FILE")
fi

# Count .md files (excluding .gitkeep) in both folders
NEEDS_COUNT=$(find "$NEEDS_ACTION" -name "*.md" -not -name ".gitkeep" 2>/dev/null | wc -l)
APPROVED_COUNT=$(find "$APPROVED" -name "*.md" -not -name ".gitkeep" 2>/dev/null | wc -l)
TOTAL=$((NEEDS_COUNT + APPROVED_COUNT))

echo "[Ralph Wiggum] Iteration: $CURRENT/$MAX_ITERATIONS | Needs_Action: $NEEDS_COUNT | Approved: $APPROVED_COUNT" >&2

if [ "$TOTAL" -gt 0 ] && [ "$CURRENT" -lt "$MAX_ITERATIONS" ]; then
    NEXT=$((CURRENT + 1))
    echo "$NEXT" > "$COUNTER_FILE"
    echo "[Ralph Wiggum] $TOTAL items remaining. Continuing (iteration $NEXT/$MAX_ITERATIONS)..." >&2
    exit 2
else
    if [ "$CURRENT" -ge "$MAX_ITERATIONS" ]; then
        echo "[Ralph Wiggum] Max iterations ($MAX_ITERATIONS) reached. Exiting." >&2
    else
        echo "[Ralph Wiggum] All queues empty. Work complete!" >&2
    fi
    rm -f "$COUNTER_FILE"
    exit 0
fi
```

---

## Cron: Weekly CEO Briefing

### scripts/cron/weekly_ceo_briefing.sh

```bash
#!/usr/bin/env bash
# Weekly CEO Briefing — Run Sunday at 10 PM
# crontab: 0 22 * * 0 /path/to/junior-huzair/scripts/cron/weekly_ceo_briefing.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"

echo "[$(date)] Running weekly CEO briefing..."
claude -p "Use the /ceo-briefing skill to generate this week's Monday Morning CEO Briefing. Include Odoo financial data." \
  --allowedTools "Read,Write,Edit,Glob,Grep,mcp__odoo__list_invoices,mcp__odoo__get_account_summary,mcp__odoo__search_partners"

echo "[$(date)] CEO briefing complete."
```

```bash
chmod +x scripts/cron/weekly_ceo_briefing.sh
```

---

## Verification Checklist (Gold)

```bash
# 1. Start Odoo
docker compose up -d
# Wait for Odoo to start, create DB at http://localhost:8069

# 2. Test Odoo MCP
claude -p "Use the search_partners tool to search for partners with name 'admin'"
claude -p "Use the get_account_summary tool"

# 3. Test CEO Briefing
claude  # then type: /ceo-briefing
ls vault/Briefings/*Monday*  # Should have briefing file

# 4. Test Invoice Flow
claude  # then type: /invoice-flow Create invoice for Client A, $1500 for consulting
ls vault/Pending_Approval/  # Should have approval file

# 5. Test Social Campaign
claude  # then type: /social-campaign AI automation trends
ls vault/Pending_Approval/  # Should have 4 approval files (one per platform)

# 6. Test Ralph Wiggum (Gold)
# Create 3 test items in Needs_Action
for i in 1 2 3; do echo "---\ntype: task\nstatus: pending\n---\nTest $i" > "vault/Needs_Action/TEST_$i.md"; done
# Run Claude — should process all before exiting
claude -p "Process all items in vault/Needs_Action/"

# 7. Test Error Recovery
claude  # then type: /error-recovery

# 8. Full audit trail
cat vault/Logs/$(date +%Y-%m-%d).jsonl | python3 -m json.tool | head -50
```

---

## Git Commit

```bash
git add .
git commit -m "Phase 3 (Gold): Odoo MCP, Facebook MCP, CEO briefing, social campaigns, error recovery"
```

---

## Next Step

Update `CLAUDE.md` line 5 to:
```
**Active: Phase 4 (Platinum)** → Read `phases/phase-4-platinum.md` before starting work.
```
