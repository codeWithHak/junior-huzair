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
