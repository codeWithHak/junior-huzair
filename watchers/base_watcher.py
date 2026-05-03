"""Abstract base class for all Junior Huzair watchers.

All watchers inherit from BaseWatcher and implement:
- check_for_updates(): detect new items from a source
- create_action_file(): write .md file to Needs_Action
"""

import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path

from junior_huzair.audit import log_action
from junior_huzair.config import NEEDS_ACTION_PATH, VAULT_PATH


class BaseWatcher(ABC):
    """Base class for all watchers.

    Subclasses must implement check_for_updates() and create_action_file().
    The run() method handles the polling loop, error recovery, and logging.
    """

    def __init__(self, check_interval: int = 60):
        """Initialize the watcher.

        Args:
            check_interval: Seconds between checks (default 60).
        """
        self.vault_path = VAULT_PATH
        self.needs_action = NEEDS_ACTION_PATH
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        self.is_running = False

    @abstractmethod
    def check_for_updates(self) -> list:
        """Check the source for new items to process.

        Returns:
            List of new items (format depends on watcher type).
        """

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create a .md action file in Needs_Action from the given item.

        Args:
            item: An item from check_for_updates().

        Returns:
            Path to the created .md file.
        """

    def on_start(self) -> None:
        """Called once when the watcher starts. Override for setup logic."""

    def on_stop(self) -> None:
        """Called once when the watcher stops. Override for cleanup logic."""

    def run(self) -> None:
        """Main polling loop. Runs until interrupted."""
        self.is_running = True
        watcher_name = self.__class__.__name__

        self.logger.info(f"Starting {watcher_name} (interval: {self.check_interval}s)")
        log_action(
            action_type="watcher_started",
            actor=watcher_name.lower(),
            target=watcher_name,
            parameters={"check_interval": self.check_interval},
        )

        self.on_start()

        try:
            while self.is_running:
                try:
                    items = self.check_for_updates()
                    for item in items:
                        try:
                            filepath = self.create_action_file(item)
                            self.logger.info(f"Created action file: {filepath.name}")
                            log_action(
                                action_type="action_file_created",
                                actor=watcher_name.lower(),
                                target=str(filepath),
                            )
                        except Exception as e:
                            self.logger.error(f"Failed to create action file: {e}")
                            log_action(
                                action_type="action_file_failed",
                                actor=watcher_name.lower(),
                                parameters={"error": str(e)},
                                result="error",
                            )
                except Exception as e:
                    self.logger.error(f"Error checking for updates: {e}")
                    log_action(
                        action_type="watcher_error",
                        actor=watcher_name.lower(),
                        parameters={"error": str(e)},
                        result="error",
                    )

                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.logger.info(f"Stopping {watcher_name} (keyboard interrupt)")
        finally:
            self.is_running = False
            self.on_stop()
            log_action(
                action_type="watcher_stopped",
                actor=watcher_name.lower(),
                target=watcher_name,
            )
