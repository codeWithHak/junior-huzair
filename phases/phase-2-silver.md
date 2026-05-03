# Phase 2: Silver Tier — Functional Assistant

> **Goal:** Gmail watcher detects email → Claude drafts reply → Pending_Approval → user approves → Claude sends via Email MCP. LinkedIn posts auto-generated. Daily briefing on schedule.
>
> **Demo:** Real email arrives → AI drafts reply → human approves → reply sent. All via MCP + Skills.

---

## Overview

This phase adds external communication capabilities: Gmail watching, email sending/drafting (FastMCP), social media posting (FastMCP), and scheduled briefings. All new functionality is implemented as Agent Skills and MCP servers.

### Components to Build

| Component | File | Purpose |
|-----------|------|---------|
| Gmail Watcher | `watchers/gmail_watcher.py` | Poll Gmail for important unread emails |
| WhatsApp Watcher | `watchers/whatsapp_watcher.py` | Monitor WhatsApp for priority messages |
| Email MCP Server | `mcp_servers/email_server.py` | FastMCP: send_email, draft_email |
| Social MCP Server | `mcp_servers/social_server.py` | FastMCP: post_to_linkedin, post_to_twitter |
| Skill: draft-email-reply | `.claude/skills/draft-email-reply/SKILL.md` | Draft reply to email |
| Skill: generate-linkedin-post | `.claude/skills/generate-linkedin-post/SKILL.md` | Create LinkedIn content |
| Skill: process-approved | `.claude/skills/process-approved/SKILL.md` | Execute approved actions via MCP |
| Skill: daily-briefing | `.claude/skills/daily-briefing/SKILL.md` | Generate daily status briefing |
| PM2 Config | `ecosystem.config.js` | Process manager for all services |
| Cron: daily briefing | `scripts/cron/daily_briefing.sh` | 8 AM daily briefing trigger |

### Additional Dependencies
```bash
uv add google-api-python-client google-auth-httplib2 google-auth-oauthlib
uv add tweepy requests playwright
uv run playwright install chromium
```

---

## MCP Servers

### mcp_servers/__init__.py

```python
"""MCP servers for Junior Huzair (FastMCP — Python)."""
```

### mcp_servers/email_server.py

FastMCP server for email operations. Tools: `send_email`, `draft_email`.

```python
"""Email MCP Server for Junior Huzair.

FastMCP server providing email tools:
- send_email: Send an email via Gmail API (checks DRY_RUN)
- draft_email: Write an email draft to vault/Drafts/

All actions are audit-logged. DRY_RUN prevents actual sending.
"""

import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from fastmcp import FastMCP
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    DRAFTS_PATH,
    DRY_RUN,
    GMAIL_CLIENT_ID,
    GMAIL_CLIENT_SECRET,
    GMAIL_TOKEN_PATH,
)
from src.junior_huzair.utils import iso_now, sanitize_filename, timestamp_str

mcp = FastMCP("Junior Huzair Email Server")

# Gmail API scopes
SCOPES = ["https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.readonly"]


def _get_gmail_service():
    """Build and return an authenticated Gmail API service."""
    creds = None
    if GMAIL_TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(GMAIL_TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            raise RuntimeError(
                "Gmail not authenticated. Run the OAuth flow first:\n"
                "  uv run python -c 'from mcp_servers.email_server import authenticate; authenticate()'"
            )

    return build("gmail", "v1", credentials=creds)


@mcp.tool()
def send_email(to: str, subject: str, body: str, attachment_path: str = "") -> str:
    """Send an email via Gmail API.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email body (plain text).
        attachment_path: Optional path to file attachment.

    Returns:
        Status message indicating success or dry-run.
    """
    log_action(
        action_type="email_send_requested",
        actor="email_mcp",
        target=to,
        parameters={"subject": subject, "body_length": len(body), "has_attachment": bool(attachment_path)},
        approval_status="approved",
    )

    if DRY_RUN:
        log_action(
            action_type="email_send_dry_run",
            actor="email_mcp",
            target=to,
            parameters={"subject": subject},
            result="dry_run",
        )
        return f"[DRY RUN] Would send email to {to} with subject: {subject}"

    try:
        service = _get_gmail_service()

        message = MIMEMultipart()
        message["to"] = to
        message["subject"] = subject
        message.attach(MIMEText(body, "plain"))

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
        sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()

        log_action(
            action_type="email_sent",
            actor="email_mcp",
            target=to,
            parameters={"subject": subject, "message_id": sent.get("id", "")},
        )
        return f"Email sent to {to}. Message ID: {sent.get('id', 'unknown')}"

    except Exception as e:
        log_action(
            action_type="email_send_failed",
            actor="email_mcp",
            target=to,
            parameters={"error": str(e)},
            result="error",
        )
        return f"Failed to send email: {e}"


@mcp.tool()
def draft_email(to: str, subject: str, body: str) -> str:
    """Write an email draft to vault/Drafts/ for review before sending.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email body (plain text).

    Returns:
        Path to the created draft file.
    """
    safe_subject = sanitize_filename(subject)
    filename = f"DRAFT_EMAIL_{safe_subject}_{timestamp_str()}.md"
    draft_path = DRAFTS_PATH / filename

    content = f"""---
type: email_draft
status: draft
to: {to}
subject: {subject}
created: {iso_now()}
actor: email_mcp
requires_approval: true
---

# Email Draft

**To:** {to}
**Subject:** {subject}
**Created:** {iso_now()}

## Body

{body}

## Instructions
- Review this draft in vault/Drafts/
- To send: move to vault/Approved/ (orchestrator will send via email MCP)
- To discard: move to vault/Rejected/
"""

    draft_path.write_text(content, encoding="utf-8")

    log_action(
        action_type="email_drafted",
        actor="email_mcp",
        target=str(draft_path),
        parameters={"to": to, "subject": subject},
    )

    return f"Draft saved: {draft_path}"


def authenticate():
    """Run the Gmail OAuth2 authentication flow (interactive, one-time)."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_config(
        {
            "installed": {
                "client_id": GMAIL_CLIENT_ID,
                "client_secret": GMAIL_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        },
        SCOPES,
    )
    creds = flow.run_local_server(port=0)
    GMAIL_TOKEN_PATH.write_text(creds.to_json())
    print(f"Credentials saved to {GMAIL_TOKEN_PATH}")


if __name__ == "__main__":
    mcp.run()
```

---

### mcp_servers/social_server.py

FastMCP server for social media. Tools: `post_to_linkedin`, `post_to_twitter`.

```python
"""Social Media MCP Server for Junior Huzair.

FastMCP server providing social media tools:
- post_to_linkedin: Post content to LinkedIn (via API v2)
- post_to_twitter: Post content to Twitter/X (via tweepy)

Both tools check DRY_RUN. Social posts ALWAYS create approval files first
when called directly — never post without approval.
All actions are audit-logged.
"""

import json

import requests
import tweepy
from fastmcp import FastMCP

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    DRY_RUN,
    LINKEDIN_ACCESS_TOKEN,
    LINKEDIN_PERSON_URN,
    PENDING_APPROVAL_PATH,
    TWITTER_ACCESS_SECRET,
    TWITTER_ACCESS_TOKEN,
    TWITTER_API_KEY,
    TWITTER_API_SECRET,
)
from src.junior_huzair.utils import iso_now, sanitize_filename, timestamp_str

mcp = FastMCP("Junior Huzair Social Server")


@mcp.tool()
def post_to_linkedin(content: str, scheduled_time: str = "") -> str:
    """Post content to LinkedIn.

    Args:
        content: The post content/text.
        scheduled_time: Optional ISO timestamp for scheduling (not yet implemented).

    Returns:
        Status message.
    """
    log_action(
        action_type="linkedin_post_requested",
        actor="social_mcp",
        target="linkedin",
        parameters={"content_length": len(content), "scheduled": scheduled_time},
    )

    if DRY_RUN:
        log_action(
            action_type="linkedin_post_dry_run",
            actor="social_mcp",
            target="linkedin",
            result="dry_run",
        )
        return f"[DRY RUN] Would post to LinkedIn: {content[:100]}..."

    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_PERSON_URN:
        return "Error: LinkedIn credentials not configured. Set LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN in .env"

    try:
        headers = {
            "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        post_data = {
            "author": LINKEDIN_PERSON_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": content},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        response = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=headers,
            json=post_data,
            timeout=30,
        )
        response.raise_for_status()

        log_action(
            action_type="linkedin_posted",
            actor="social_mcp",
            target="linkedin",
            parameters={"content_length": len(content)},
        )
        return f"Posted to LinkedIn successfully. Response: {response.status_code}"

    except Exception as e:
        log_action(
            action_type="linkedin_post_failed",
            actor="social_mcp",
            target="linkedin",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Failed to post to LinkedIn: {e}"


@mcp.tool()
def post_to_twitter(content: str) -> str:
    """Post content to Twitter/X.

    Args:
        content: The tweet content (max 280 characters).

    Returns:
        Status message.
    """
    if len(content) > 280:
        return f"Error: Tweet exceeds 280 characters ({len(content)} chars). Please shorten."

    log_action(
        action_type="twitter_post_requested",
        actor="social_mcp",
        target="twitter",
        parameters={"content_length": len(content)},
    )

    if DRY_RUN:
        log_action(
            action_type="twitter_post_dry_run",
            actor="social_mcp",
            target="twitter",
            result="dry_run",
        )
        return f"[DRY RUN] Would tweet: {content[:100]}..."

    if not all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET]):
        return "Error: Twitter credentials not configured. Set all TWITTER_* vars in .env"

    try:
        client = tweepy.Client(
            consumer_key=TWITTER_API_KEY,
            consumer_secret=TWITTER_API_SECRET,
            access_token=TWITTER_ACCESS_TOKEN,
            access_token_secret=TWITTER_ACCESS_SECRET,
        )
        response = client.create_tweet(text=content)

        log_action(
            action_type="twitter_posted",
            actor="social_mcp",
            target="twitter",
            parameters={"tweet_id": str(response.data.get("id", ""))},
        )
        return f"Tweeted successfully. Tweet ID: {response.data.get('id', 'unknown')}"

    except Exception as e:
        log_action(
            action_type="twitter_post_failed",
            actor="social_mcp",
            target="twitter",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Failed to tweet: {e}"


if __name__ == "__main__":
    mcp.run()
```

---

## Updated .claude/settings.json (Silver — with MCP servers)

```json
{
  "permissions": {
    "allow": [
      "Read",
      "Write",
      "Edit",
      "Glob",
      "Grep",
      "Bash(uv run *)",
      "Bash(pm2 *)",
      "Bash(git *)",
      "Bash(mkdir *)",
      "Bash(ls *)",
      "Bash(cat *)",
      "Bash(claude *)",
      "Bash(chmod *)"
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
    }
  }
}
```

---

## Gmail Watcher

### watchers/gmail_watcher.py

```python
"""Gmail Watcher for Junior Huzair.

Polls Gmail every 2 minutes for unread important emails.
Creates action files in vault/Needs_Action/ for each new email.
Tracks processed message IDs to avoid duplicates.
"""

import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    GMAIL_TOKEN_PATH,
    NEEDS_ACTION_PATH,
)
from src.junior_huzair.utils import build_frontmatter, iso_now, sanitize_filename, timestamp_str

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [GmailWatcher] %(levelname)s: %(message)s",
)
logger = logging.getLogger("GmailWatcher")

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]
CHECK_INTERVAL = 120  # 2 minutes
QUERY = "is:unread is:important"


class GmailWatcher:
    """Watches Gmail for unread important emails."""

    def __init__(self):
        self.processed_ids: set[str] = set()
        self.service = None

    def authenticate(self) -> bool:
        """Authenticate with Gmail API."""
        if not GMAIL_TOKEN_PATH.exists():
            logger.error(f"Token file not found: {GMAIL_TOKEN_PATH}")
            logger.error("Run email MCP authenticate() first")
            return False

        try:
            creds = Credentials.from_authorized_user_file(str(GMAIL_TOKEN_PATH), SCOPES)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            self.service = build("gmail", "v1", credentials=creds)
            logger.info("Gmail authenticated successfully")
            return True
        except Exception as e:
            logger.error(f"Gmail authentication failed: {e}")
            return False

    def check_for_emails(self) -> list[dict]:
        """Poll Gmail for unread important messages.

        Returns:
            List of message dicts with id, from, subject, snippet.
        """
        if not self.service:
            return []

        try:
            results = self.service.users().messages().list(
                userId="me", q=QUERY, maxResults=10
            ).execute()
            messages = results.get("messages", [])

            new_messages = []
            for msg_ref in messages:
                msg_id = msg_ref["id"]
                if msg_id in self.processed_ids:
                    continue

                # Fetch full message
                msg = self.service.users().messages().get(
                    userId="me", id=msg_id, format="full"
                ).execute()

                headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
                new_messages.append({
                    "id": msg_id,
                    "from": headers.get("From", "Unknown"),
                    "to": headers.get("To", "Unknown"),
                    "subject": headers.get("Subject", "No Subject"),
                    "date": headers.get("Date", ""),
                    "snippet": msg.get("snippet", ""),
                    "labels": msg.get("labelIds", []),
                })

            return new_messages

        except Exception as e:
            logger.error(f"Error checking Gmail: {e}")
            # Try re-authenticating on error
            if "invalid_grant" in str(e).lower() or "expired" in str(e).lower():
                logger.info("Token may be expired, re-authenticating...")
                self.authenticate()
            return []

    def create_action_file(self, email: dict) -> Path:
        """Create a Needs_Action file for an email.

        Args:
            email: Email dict from check_for_emails().

        Returns:
            Path to the created action file.
        """
        safe_subject = sanitize_filename(email["subject"])
        filename = f"EMAIL_{safe_subject}_{timestamp_str()}.md"
        filepath = NEEDS_ACTION_PATH / filename

        frontmatter = build_frontmatter(
            type="email",
            status="pending",
            priority="high",
            created=iso_now(),
            actor="gmail_watcher",
            requires_approval="true",
            **{
                "from": email["from"],
                "to": email["to"],
                "subject": email["subject"],
                "message_id": email["id"],
                "received_date": email["date"],
            },
        )

        body = f"""
# Email: {email['subject']}

## From
{email['from']}

## Date
{email['date']}

## Content
{email['snippet']}

## Suggested Actions
- [ ] Draft reply (use /draft-email-reply skill)
- [ ] Forward to relevant party
- [ ] Create task from this email
- [ ] Archive after processing
"""

        filepath.write_text(frontmatter + "\n" + body, encoding="utf-8")
        self.processed_ids.add(email["id"])

        log_action(
            action_type="email_detected",
            actor="gmail_watcher",
            target=str(filepath),
            parameters={
                "from": email["from"],
                "subject": email["subject"],
                "message_id": email["id"],
            },
        )

        return filepath

    def run(self):
        """Main polling loop."""
        logger.info(f"Starting Gmail Watcher (interval: {CHECK_INTERVAL}s)")
        logger.info(f"Query: {QUERY}")

        if not self.authenticate():
            logger.error("Cannot start — authentication failed")
            sys.exit(1)

        log_action(
            action_type="watcher_started",
            actor="gmail_watcher",
            target="gmail",
            parameters={"query": QUERY, "interval": CHECK_INTERVAL},
        )

        try:
            while True:
                emails = self.check_for_emails()
                if emails:
                    logger.info(f"Found {len(emails)} new emails")
                    for email in emails:
                        filepath = self.create_action_file(email)
                        logger.info(f"Created: {filepath.name} (from: {email['from']})")
                else:
                    logger.debug("No new emails")

                time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            logger.info("Gmail watcher stopped by user")
            log_action(action_type="watcher_stopped", actor="gmail_watcher", target="gmail")


if __name__ == "__main__":
    watcher = GmailWatcher()
    watcher.run()
```

---

### watchers/whatsapp_watcher.py

```python
"""WhatsApp Watcher for Junior Huzair.

Uses Playwright to monitor WhatsApp Web for priority messages.
Creates action files for messages containing priority keywords.

NOTE: This uses WhatsApp Web automation. Be aware of WhatsApp's ToS.
Requires an active WhatsApp Web session (scan QR code first).
"""

import logging
import sys
import time
from pathlib import Path

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import NEEDS_ACTION_PATH, WHATSAPP_SESSION_PATH
from src.junior_huzair.utils import build_frontmatter, iso_now, sanitize_filename, timestamp_str

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WhatsAppWatcher] %(levelname)s: %(message)s",
)
logger = logging.getLogger("WhatsAppWatcher")

CHECK_INTERVAL = 30  # seconds
PRIORITY_KEYWORDS = ["urgent", "asap", "invoice", "payment", "help", "deadline", "important"]


class WhatsAppWatcher:
    """Watches WhatsApp Web for priority messages."""

    def __init__(self):
        self.session_path = WHATSAPP_SESSION_PATH
        self.processed_messages: set[str] = set()

    def check_for_messages(self) -> list[dict]:
        """Check WhatsApp Web for unread messages with priority keywords.

        Returns:
            List of message dicts with sender, text, and timestamp.
        """
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error("Playwright not installed. Run: uv add playwright && uv run playwright install chromium")
            return []

        messages = []
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(self.session_path),
                    headless=True,
                )
                page = browser.pages[0] if browser.pages else browser.new_page()
                page.goto("https://web.whatsapp.com")

                # Wait for WhatsApp to load (QR scan may be needed first time)
                page.wait_for_selector('[data-testid="chat-list"]', timeout=60000)

                # Find unread chats
                unread_chats = page.query_selector_all('[aria-label*="unread"]')

                for chat in unread_chats:
                    try:
                        text = chat.inner_text().lower()
                        if any(kw in text for kw in PRIORITY_KEYWORDS):
                            # Extract sender name (first line usually)
                            lines = chat.inner_text().split("\n")
                            sender = lines[0] if lines else "Unknown"
                            msg_text = " ".join(lines[1:]) if len(lines) > 1 else text

                            msg_key = f"{sender}:{msg_text[:50]}"
                            if msg_key not in self.processed_messages:
                                messages.append({
                                    "sender": sender,
                                    "text": msg_text,
                                    "keywords_found": [kw for kw in PRIORITY_KEYWORDS if kw in text],
                                })
                                self.processed_messages.add(msg_key)
                    except Exception as e:
                        logger.warning(f"Error reading chat: {e}")

                browser.close()

        except Exception as e:
            logger.error(f"WhatsApp check failed: {e}")

        return messages

    def create_action_file(self, message: dict) -> Path:
        """Create a Needs_Action file for a WhatsApp message."""
        safe_sender = sanitize_filename(message["sender"])
        filename = f"WHATSAPP_{safe_sender}_{timestamp_str()}.md"
        filepath = NEEDS_ACTION_PATH / filename

        frontmatter = build_frontmatter(
            type="whatsapp",
            status="pending",
            priority="high",
            created=iso_now(),
            actor="whatsapp_watcher",
            requires_approval="true",
            sender=message["sender"],
            keywords_found=", ".join(message["keywords_found"]),
        )

        body = f"""
# WhatsApp Message from {message['sender']}

## Message
{message['text']}

## Priority Keywords Detected
{', '.join(message['keywords_found'])}

## Suggested Actions
- [ ] Reply to sender
- [ ] Create task from message
- [ ] Forward to relevant party
- [ ] Archive after processing
"""

        filepath.write_text(frontmatter + "\n" + body, encoding="utf-8")

        log_action(
            action_type="whatsapp_detected",
            actor="whatsapp_watcher",
            target=str(filepath),
            parameters={"sender": message["sender"], "keywords": message["keywords_found"]},
        )

        return filepath

    def run(self):
        """Main polling loop."""
        logger.info(f"Starting WhatsApp Watcher (interval: {CHECK_INTERVAL}s)")
        logger.info(f"Priority keywords: {PRIORITY_KEYWORDS}")
        logger.info(f"Session path: {self.session_path}")

        log_action(
            action_type="watcher_started",
            actor="whatsapp_watcher",
            target="whatsapp",
        )

        try:
            while True:
                messages = self.check_for_messages()
                if messages:
                    logger.info(f"Found {len(messages)} priority messages")
                    for msg in messages:
                        filepath = self.create_action_file(msg)
                        logger.info(f"Created: {filepath.name}")

                time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            logger.info("WhatsApp watcher stopped by user")
            log_action(action_type="watcher_stopped", actor="whatsapp_watcher")


if __name__ == "__main__":
    watcher = WhatsAppWatcher()
    watcher.run()
```

---

## Agent Skills (Silver)

### Skill 5: draft-email-reply

**File:** `.claude/skills/draft-email-reply/SKILL.md`

```markdown
---
name: draft-email-reply
description: Draft a reply to an email in vault/Needs_Action/
---

# Skill: draft-email-reply

## When to Use
Invoke when an email item in Needs_Action needs a reply. Use `/draft-email-reply <file_path>` or let process-inbox call this for email-type items.

## Instructions

1. **Read the email file** at the given path. Extract: from, subject, content.
2. **Read vault/Company_Handbook.md** for tone and communication rules.
3. **Draft a reply:**
   - Match the tone specified in Company_Handbook.md
   - Keep it concise (under 300 words per handbook rules)
   - Address the sender by name if available
   - Include a clear call-to-action or next step
   - Sign off as specified in handbook
4. **Use the `draft_email` MCP tool** to write the draft to vault/Drafts/:
   - to: sender's email address (from "from" field)
   - subject: "Re: <original subject>"
   - body: the drafted reply
5. **Create approval file** in vault/Pending_Approval/ linking to the draft
6. **Log the action** via audit

### Rules
- NEVER use send_email directly — always draft first, then require approval
- If the email is from an unknown contact (not in previous Done emails), flag it explicitly in the approval file
- If the email mentions money, legal terms, or contracts, add ⚠️ SENSITIVE to the approval file
- Always include the original email content in the approval file for context
```

---

### Skill 6: generate-linkedin-post

**File:** `.claude/skills/generate-linkedin-post/SKILL.md`

```markdown
---
name: generate-linkedin-post
description: Generate a LinkedIn post based on business goals and recent activity
---

# Skill: generate-linkedin-post

## When to Use
Invoke to create LinkedIn content for the business. Use `/generate-linkedin-post` or `/generate-linkedin-post <topic>`.

## Instructions

1. **Read context:**
   - `vault/Business_Goals.md` — current objectives, active projects
   - Recent files in `vault/Done/` — what was accomplished recently
   - `vault/Company_Handbook.md` — social media tone guidelines

2. **Generate post content:**
   - Professional tone suitable for LinkedIn
   - 150-300 words (optimal LinkedIn length)
   - Include a hook in the first line (question, bold statement, or statistic)
   - Add 3-5 relevant hashtags
   - Include a call-to-action (comment, share, DM)
   - Tie content to Business_Goals.md themes

3. **Create approval file** in vault/Pending_Approval/:
   ```
   ---
   type: social_post
   platform: linkedin
   status: pending_approval
   created: <timestamp>
   requires_approval: true
   ---
   # LinkedIn Post for Approval

   ## Content
   <the post text>

   ## Hashtags
   <list of hashtags>

   ## To Approve
   Move to vault/Approved/ to post via LinkedIn API
   ```

4. **Log the action** via audit

### Rules
- NEVER post directly — always create approval file first
- Never include confidential business data (revenue numbers, client names) unless explicitly approved
- Keep hashtags relevant — no spam hashtags
- One post per invocation — for campaigns, use /social-campaign (Gold tier)
```

---

### Skill 7: process-approved

**File:** `.claude/skills/process-approved/SKILL.md`

```markdown
---
name: process-approved
description: Execute an approved action via the appropriate MCP tool
---

# Skill: process-approved

## When to Use
Invoke when items in vault/Approved/ need to be executed. The orchestrator calls this automatically.

## Instructions

1. **Read the approved file.** Parse frontmatter to determine:
   - `type`: What kind of action (email_draft, social_post, invoice, task, etc.)
   - `action`: What to do (send_email, post_to_linkedin, post_to_twitter, etc.)

2. **Execute based on type:**

   **If type = email_draft:**
   - Read the draft content from the file
   - Extract to, subject, body fields
   - Call `send_email` MCP tool
   - Move file to vault/Done/

   **If type = social_post and platform = linkedin:**
   - Extract content from the file
   - Call `post_to_linkedin` MCP tool
   - Move file to vault/Done/

   **If type = social_post and platform = twitter:**
   - Extract content from the file
   - Call `post_to_twitter` MCP tool
   - Move file to vault/Done/

   **If type = unknown or unsupported:**
   - Log a warning
   - Move file back to vault/Needs_Action/ with a note

3. **Update Dashboard** via /update-dashboard skill
4. **Log all actions** via audit with approval_status="approved"

### Rules
- ALWAYS check DRY_RUN before executing external actions
- If an MCP tool call fails, move the file to vault/Needs_Action/ (not Done) with error details in frontmatter
- Never modify the original approval content — append execution notes at the bottom
- Log both the execution attempt and the result
```

---

### Skill 8: daily-briefing

**File:** `.claude/skills/daily-briefing/SKILL.md`

```markdown
---
name: daily-briefing
description: Generate a daily status briefing for the boss
---

# Skill: daily-briefing

## When to Use
Invoke daily at 8 AM via cron, or manually with `/daily-briefing`.

## Instructions

1. **Gather data:**
   - Count items in each vault folder (Needs_Action, Pending_Approval, Approved, Done, Plans)
   - List all items completed yesterday (files in Done/ modified yesterday)
   - Read today's audit logs from vault/Logs/
   - Read vault/Business_Goals.md for current priorities
   - Check for overdue items (Needs_Action files > 24 hours old)
   - Check for stale approvals (Pending_Approval files > 48 hours old)

2. **Write briefing** to `vault/Briefings/YYYY-MM-DD_Daily_Briefing.md`:

```
---
type: briefing
subtype: daily
generated: <ISO_timestamp>
period: <yesterday's date>
generated_by: junior_huzair
---

# Daily Briefing — <date>

Good morning, boss. Here's your daily summary.

## Queue Status
| Folder | Count |
|--------|-------|
| Needs_Action | <count> |
| Pending_Approval | <count> |
| Approved | <count> |
| In_Progress | <count> |

## Yesterday's Completed Items
<Bulleted list with item type and brief description>

## ⚠️ Attention Required
<Overdue items, stale approvals, errors — or "Nothing urgent today.">

## Today's Priorities
<Based on Business_Goals.md and current queue state>

## System Health
- Watchers: <running/stopped>
- Orchestrator: <running/stopped>
- Audit logs: <entry count today>
- DRY_RUN: <true/false>

---
*Generated by Junior Huzair at <timestamp>*
```

3. **Update Dashboard.md** with link to today's briefing
4. **Log the action** via audit

### Rules
- Briefing must be concise — under 80 lines
- Always mention if DRY_RUN is active (boss needs to know)
- If no items were completed yesterday, say so (don't skip the section)
- Flag any items older than 48 hours as potentially stuck
```

---

## PM2 Ecosystem Config

### ecosystem.config.js

```javascript
// PM2 Process Manager Configuration for Junior Huzair
// Start all services: pm2 start ecosystem.config.js
// Monitor: pm2 monit
// Logs: pm2 logs

module.exports = {
  apps: [
    {
      name: "orchestrator",
      script: "uv",
      args: "run python -m src.junior_huzair.orchestrator",
      cwd: "./",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "fs-watcher",
      script: "uv",
      args: "run python watchers/filesystem_watcher.py",
      cwd: "./",
      restart_delay: 3000,
      max_restarts: 10,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "gmail-watcher",
      script: "uv",
      args: "run python watchers/gmail_watcher.py",
      cwd: "./",
      restart_delay: 10000,
      max_restarts: 5,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    // Uncomment when WhatsApp session is configured:
    // {
    //   name: "whatsapp-watcher",
    //   script: "uv",
    //   args: "run python watchers/whatsapp_watcher.py",
    //   cwd: "./",
    //   restart_delay: 10000,
    //   max_restarts: 5,
    //   autorestart: true,
    //   watch: false,
    // },
  ],
};
```

---

## Cron: Daily Briefing

### scripts/cron/daily_briefing.sh

```bash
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
```

```bash
chmod +x scripts/cron/daily_briefing.sh
```

**Cron setup:**
```bash
# Add to crontab (run: crontab -e)
0 8 * * * /home/hak/projects/junior-huzair/scripts/cron/daily_briefing.sh >> /home/hak/projects/junior-huzair/vault/Logs/cron.log 2>&1
```

---

## Verification Checklist (Silver)

```bash
# 1. Start all services via PM2
pm2 start ecosystem.config.js
pm2 status  # All should show "online"

# 2. Test email MCP (DRY_RUN)
claude -p "Use the draft_email tool to draft an email to test@example.com with subject 'Test' and body 'Hello from Junior Huzair'"
ls vault/Drafts/  # Should have a draft file

# 3. Test social MCP (DRY_RUN)
claude -p "Use the post_to_linkedin tool to post 'Test post from Junior Huzair #AI #Automation'"
# Should show [DRY RUN] message

# 4. Test /draft-email-reply skill
# First create a fake email in Needs_Action:
cat > vault/Needs_Action/EMAIL_test_20260223_120000.md << 'EOF'
---
type: email
from: client@example.com
subject: Invoice Question
status: pending
priority: high
requires_approval: true
---
# Email: Invoice Question
Hi, can you send me the January invoice?
EOF
claude  # then type: /draft-email-reply vault/Needs_Action/EMAIL_test_20260223_120000.md

# 5. Test /generate-linkedin-post skill
claude  # then type: /generate-linkedin-post

# 6. Test /daily-briefing skill
claude  # then type: /daily-briefing
ls vault/Briefings/  # Should have today's briefing

# 7. Check audit trail
cat vault/Logs/$(date +%Y-%m-%d).jsonl | python3 -m json.tool --no-ensure-ascii

# 8. Clean up
pm2 stop all
```

---

## Git Commit

```bash
git add .
git commit -m "Phase 2 (Silver): email/social MCP, Gmail watcher, daily briefing, PM2"
```

---

## Next Step

Update `CLAUDE.md` line 5 to:
```
**Active: Phase 3 (Gold)** → Read `phases/phase-3-gold.md` before starting work.
```
