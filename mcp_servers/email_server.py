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
subject: "{subject}"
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
