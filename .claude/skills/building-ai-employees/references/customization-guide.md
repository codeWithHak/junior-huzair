# Customization Guide for AI Employees

## What Varies Per Business

Every AI employee uses the same architecture (vault, watchers, orchestrator, MCP, skills).
What changes is the **business logic layer**.

---

## Step 1: Identify the Business Domain

| Domain | Key Watchers | Key MCP Servers | Key Skills |
|--------|-------------|-----------------|------------|
| **Consulting** | Gmail, Calendar | Email, Invoice (Xero/QuickBooks) | draft-email-reply, invoice-flow, ceo-briefing |
| **E-commerce** | Order webhook, Support inbox | Shopify API, Email, Stripe | process-order, handle-refund, inventory-alert |
| **Agency** | Slack, Jira, Email | Email, Social, Project mgmt | draft-email-reply, social-campaign, weekly-audit |
| **Real Estate** | Email, WhatsApp | Email, CRM (HubSpot) | draft-email-reply, schedule-viewing, generate-listing |
| **Healthcare** | Patient portal, Email | EHR API, Email | triage-inquiry, schedule-appointment, daily-briefing |
| **Legal** | Email, Document drops | Email, Document mgmt | draft-email-reply, summarize-document, invoice-flow |
| **Accounting** | Email, Bank feeds | Xero/QuickBooks, Email | reconcile-transactions, invoice-flow, weekly-audit |

---

## Step 2: Customize Company_Handbook.md

This file defines the AI's personality and rules. Adapt per business:

```markdown
# Company Handbook

## Identity
- Name: [AI Employee Name]
- Role: [Executive Assistant / Operations Manager / etc.]
- Personality: [Professional / Friendly / Formal]

## Communication Rules
- Tone: [Match business culture]
- Sign-off: [Business-specific signature]
- Languages: [Primary + secondary languages]

## Approval Matrix
| Action | Auto-approve? | Approver |
|--------|--------------|----------|
| [List business-specific actions] | yes/no | [Role] |

## Business-Specific Rules
- [Industry compliance requirements]
- [Data handling policies]
- [Client communication protocols]
```

### Approval Matrix Examples

**Consulting Firm:**
```
| Action | Auto | Approver |
|--------|------|----------|
| Reply to existing client | yes | - |
| Reply to new contact | no | CEO |
| Invoice < $1,000 | yes | - |
| Invoice >= $1,000 | no | CEO |
| Social media post | no | Marketing |
| Financial report | no | CFO |
```

**E-commerce:**
```
| Action | Auto | Approver |
|--------|------|----------|
| Order confirmation | yes | - |
| Refund < $50 | yes | - |
| Refund >= $50 | no | Manager |
| Inventory reorder | no | Operations |
| Customer complaint response | no | Support Lead |
```

---

## Step 3: Customize Business_Goals.md

```markdown
# Business Goals

## Revenue Targets
- Monthly target: $[amount]
- Current month: $[amount] ([%] of target)

## Active Projects
1. [Project name] — [status] — [deadline]

## KPIs
| Metric | Target | Current |
|--------|--------|---------|
| [Business-specific KPI] | [target] | [current] |

## Priorities This Week
1. [Priority item]
```

---

## Step 4: Choose Watchers

Select based on where business inputs come from:

| Input Source | Watcher | Priority |
|-------------|---------|----------|
| Email (Gmail) | gmail_watcher.py | High — most businesses |
| File drops (invoices, docs) | filesystem_watcher.py | High — universal |
| WhatsApp messages | whatsapp_watcher.py | Medium — client-facing |
| Slack messages | slack_watcher.py | Medium — team-based |
| Webhooks (Shopify, Stripe) | webhook_watcher.py | Domain-specific |
| Calendar events | calendar_watcher.py | Medium — service businesses |
| Support tickets (Zendesk) | zendesk_watcher.py | Domain-specific |

### Building a New Watcher

```python
class NewSourceWatcher(BaseWatcher):
    def __init__(self):
        super().__init__(check_interval=120)  # Poll every 2 min
        self.processed_ids = set()
        # Initialize YOUR API client here

    def check_for_updates(self) -> list:
        # Call YOUR API
        # Filter already-processed items
        # Return list of new items
        pass

    def create_action_file(self, item) -> Path:
        # Map YOUR data to frontmatter fields:
        #   type, status, priority, created, source, requires_approval
        # Write to Needs_Action/
        # Return path
        pass
```

---

## Step 5: Choose MCP Servers

Select based on what actions the business needs:

| Action | MCP Server | API |
|--------|-----------|-----|
| Send emails | email_server.py | Gmail API |
| Post to social media | social_server.py | LinkedIn/Twitter/Facebook API |
| Create invoices | invoice_server.py | Odoo/Xero/QuickBooks API |
| Manage CRM | crm_server.py | HubSpot/Salesforce API |
| Process payments | payment_server.py | Stripe API |
| Manage projects | project_server.py | Jira/Asana/Monday API |
| Send messages | messaging_server.py | Slack/Teams API |

### Building a New MCP Server

```python
from fastmcp import FastMCP
from <package>.audit import log_action
from <package>.config import DRY_RUN

mcp = FastMCP("Your Service Name")

@mcp.tool()
def your_action(param1: str, param2: str = "") -> str:
    """What this tool does — Claude reads this docstring."""

    log_action("your_action_requested", "mcp_server",
               parameters={"param1": param1})

    if DRY_RUN:
        return f"[DRY RUN] Would do {param1}"

    # Check credentials
    if not YOUR_API_KEY:
        return "Error: API key not configured"

    # Execute action
    try:
        result = your_api.do_thing(param1, param2)
        log_action("your_action_completed", "mcp_server",
                   parameters={"result": str(result)})
        return f"Success: {result}"
    except Exception as e:
        log_action("your_action_failed", "mcp_server",
                   parameters={"error": str(e)}, result="error")
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
```

---

## Step 6: Design Agent Skills

Map business workflows to skills:

### Skill Design Process

1. **List all recurring tasks** the employee handles
2. **Group by frequency**: per-item, daily, weekly, on-demand
3. **Identify approval gates**: which tasks need human review
4. **Write SKILL.md** for each task group

### Common Skill Patterns by Domain

**Client-Facing Business:**
- draft-email-reply (per incoming email)
- schedule-meeting (per request)
- generate-proposal (on demand)
- weekly-client-report (weekly)

**Product Business:**
- process-order (per order)
- handle-refund (per request)
- inventory-alert (daily check)
- sales-report (weekly)

**Service Business:**
- triage-inquiry (per contact)
- draft-quote (per request)
- invoice-client (per project completion)
- utilization-report (weekly)

---

## Step 7: Adapt Dashboard.md

The Dashboard should surface metrics that matter to THIS business:

```markdown
# Dashboard

## Status
| Folder | Count |
|--------|-------|
| Needs Action | 0 |
| Pending Approval | 0 |
| In Progress | 0 |

## [Business-Specific Section]
<!-- Examples: -->
<!-- Revenue this month: $X -->
<!-- Open support tickets: N -->
<!-- Pending invoices: N ($X total) -->
<!-- Social posts scheduled: N -->

## Recent Activity
- [Last 5 completed items]

## Alerts
- [Overdue items, stale approvals, system issues]
```

---

## Integration Patterns

### API Authentication Patterns

| Service | Auth Method | Storage |
|---------|------------|---------|
| Gmail | OAuth2 (refresh token) | `token.json` (gitignored) |
| LinkedIn | OAuth2 (access token) | `.env` |
| Twitter/X | OAuth2 + API keys | `.env` |
| Odoo | API key + database | `.env` |
| Stripe | Secret key | `.env` |
| HubSpot | Private app token | `.env` |
| Slack | Bot token | `.env` |
| Facebook | Page access token | `.env` |

### Adding a New Integration

1. Add API credentials to `.env.example` (blank) and `.env` (real)
2. Create MCP server in `mcp_servers/`
3. Register in `.claude/settings.json` under `mcpServers`
4. Create relevant Agent Skills in `.claude/skills/`
5. Update Company_Handbook.md with approval rules for new actions
6. Test with DRY_RUN=true first

---

## Naming Conventions (Adapt Per Business)

### File Naming

```
<TYPE>_<descriptive-name>_<YYYYMMDD_HHMMSS>.md

Types per domain:
- Consulting: EMAIL, MEETING, INVOICE, PROPOSAL, REPORT
- E-commerce: ORDER, REFUND, SUPPORT, INVENTORY, REVIEW
- Agency: EMAIL, BRIEF, CAMPAIGN, REPORT, SOCIAL
- Healthcare: INQUIRY, APPOINTMENT, REFERRAL, REPORT
```

### Skill Naming

```
<verb>-<domain-noun>

Examples per domain:
- Consulting: draft-proposal, review-contract, bill-client
- E-commerce: process-order, handle-return, restock-alert
- Agency: create-campaign, schedule-post, client-report
```
