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
