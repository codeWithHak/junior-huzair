"""Filesystem watcher for Drop_Folder.

Uses the watchdog library to detect new files dropped into Drop_Folder/.
On detection:
1. Creates a metadata .md file in vault/Needs_Action/
2. Copies the original file to vault/Inbox/ for reference
3. Logs the action via audit.py
"""

import logging
import shutil
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from junior_huzair.audit import log_action
from junior_huzair.config import (
    DROP_FOLDER_PATH,
    INBOX_PATH,
    NEEDS_ACTION_PATH,
)
from junior_huzair.utils import build_frontmatter, iso_now, sanitize_filename, timestamp_str

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("FilesystemWatcher")


class DropFolderHandler(FileSystemEventHandler):
    """Handles file creation events in Drop_Folder."""

    def __init__(self):
        super().__init__()
        self.processed = set()

    def on_created(self, event):
        """Called when a file is created in Drop_Folder."""
        if event.is_directory:
            return

        source = Path(event.src_path)

        # Skip hidden files and .gitkeep
        if source.name.startswith(".") or source.name == ".gitkeep":
            return

        # Avoid processing the same file twice (watchdog can fire multiple events)
        if source.name in self.processed:
            return
        self.processed.add(source.name)

        logger.info(f"New file detected: {source.name}")

        try:
            # Wait briefly for file to finish writing
            time.sleep(0.5)

            # 1. Copy original to Inbox for reference
            inbox_dest = INBOX_PATH / source.name
            if inbox_dest.exists():
                inbox_dest = INBOX_PATH / f"{source.stem}_{timestamp_str()}{source.suffix}"
            shutil.copy2(source, inbox_dest)
            logger.info(f"Copied to Inbox: {inbox_dest.name}")

            # 2. Read file content (first 500 chars for preview)
            try:
                content_preview = source.read_text(encoding="utf-8", errors="replace")[:500]
            except Exception:
                content_preview = f"[Binary file: {source.suffix}, size: {source.stat().st_size} bytes]"

            # 3. Create action file in Needs_Action
            safe_name = sanitize_filename(source.stem)
            action_filename = f"FILE_{safe_name}_{timestamp_str()}.md"
            action_path = NEEDS_ACTION_PATH / action_filename

            file_size = source.stat().st_size
            frontmatter = build_frontmatter(
                type="file_drop",
                status="pending",
                priority="medium",
                created=iso_now(),
                actor="filesystem_watcher",
                requires_approval="false",
                original_name=source.name,
                original_path=str(source),
                file_size=str(file_size),
                inbox_copy=str(inbox_dest),
            )

            body = f"""
# File Drop: {source.name}

## Details
- **Original name:** {source.name}
- **Size:** {file_size:,} bytes
- **Type:** {source.suffix or 'no extension'}
- **Inbox copy:** `{inbox_dest}`

## Content Preview
```
{content_preview}
```

## Suggested Actions
- [ ] Review file content
- [ ] Classify and process
- [ ] Move to appropriate project folder
"""
            action_path.write_text(frontmatter + "\n" + body, encoding="utf-8")
            logger.info(f"Created action file: {action_filename}")

            # 4. Audit log
            log_action(
                action_type="file_dropped",
                actor="filesystem_watcher",
                target=str(action_path),
                parameters={
                    "original_name": source.name,
                    "file_size": file_size,
                    "inbox_copy": str(inbox_dest),
                    "action_file": str(action_path),
                },
            )

        except Exception as e:
            logger.error(f"Failed to process {source.name}: {e}")
            log_action(
                action_type="file_drop_failed",
                actor="filesystem_watcher",
                target=str(source),
                parameters={"error": str(e)},
                result="error",
            )


def main():
    """Start the filesystem watcher on Drop_Folder."""
    logger.info(f"Watching: {DROP_FOLDER_PATH}")
    logger.info(f"Action files go to: {NEEDS_ACTION_PATH}")

    # Ensure directories exist
    DROP_FOLDER_PATH.mkdir(parents=True, exist_ok=True)
    NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
    INBOX_PATH.mkdir(parents=True, exist_ok=True)

    handler = DropFolderHandler()
    observer = Observer()
    observer.schedule(handler, str(DROP_FOLDER_PATH), recursive=False)
    observer.start()

    log_action(
        action_type="watcher_started",
        actor="filesystem_watcher",
        target=str(DROP_FOLDER_PATH),
    )

    try:
        logger.info("Filesystem watcher running. Press Ctrl+C to stop.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping filesystem watcher...")
        observer.stop()

    observer.join()
    log_action(
        action_type="watcher_stopped",
        actor="filesystem_watcher",
        target=str(DROP_FOLDER_PATH),
    )
    logger.info("Filesystem watcher stopped.")


if __name__ == "__main__":
    main()
