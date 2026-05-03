"""Vault file operations for Junior Huzair.

Provides utilities for moving files between vault folders, creating
structured markdown files with frontmatter, and reading vault contents.
"""

import shutil
from pathlib import Path

from .audit import log_action
from .config import (
    APPROVED_PATH,
    DONE_PATH,
    NEEDS_ACTION_PATH,
    PENDING_APPROVAL_PATH,
    REJECTED_PATH,
    VAULT_PATH,
)
from .utils import iso_now, parse_frontmatter


def move_to_folder(file_path: Path, destination_folder: Path, actor: str = "junior_huzair") -> Path:
    """Move a file to a vault folder, updating its frontmatter status.

    Args:
        file_path: Path to the file to move.
        destination_folder: Target vault folder.
        actor: Who is performing the move.

    Returns:
        Path to the file in its new location.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    destination_folder.mkdir(parents=True, exist_ok=True)
    dest_path = destination_folder / file_path.name

    # Handle name conflicts
    if dest_path.exists():
        stem = file_path.stem
        suffix = file_path.suffix
        counter = 1
        while dest_path.exists():
            dest_path = destination_folder / f"{stem}_{counter}{suffix}"
            counter += 1

    # Update frontmatter status based on destination
    status_map = {
        str(DONE_PATH): "done",
        str(PENDING_APPROVAL_PATH): "pending_approval",
        str(APPROVED_PATH): "approved",
        str(REJECTED_PATH): "rejected",
        str(NEEDS_ACTION_PATH): "pending",
    }
    new_status = status_map.get(str(destination_folder), "in_progress")

    # Read and update content
    content = file_path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(content)
    frontmatter["status"] = new_status
    frontmatter["moved_at"] = iso_now()
    frontmatter["moved_by"] = actor

    # Rebuild file with updated frontmatter
    fm_lines = ["---"]
    for key, value in frontmatter.items():
        fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    updated_content = "\n".join(fm_lines) + "\n\n" + body

    dest_path.write_text(updated_content, encoding="utf-8")
    file_path.unlink()

    log_action(
        action_type="file_moved",
        actor=actor,
        target=str(dest_path),
        parameters={
            "from": str(file_path),
            "to": str(dest_path),
            "new_status": new_status,
        },
    )

    return dest_path


def move_to_done(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Done/."""
    return move_to_folder(file_path, DONE_PATH, actor)


def move_to_pending_approval(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Pending_Approval/."""
    return move_to_folder(file_path, PENDING_APPROVAL_PATH, actor)


def move_to_approved(file_path: Path, actor: str = "junior_huzair") -> Path:
    """Shortcut: move a file to vault/Approved/."""
    return move_to_folder(file_path, APPROVED_PATH, actor)


def list_folder(folder: Path, extension: str = ".md") -> list[Path]:
    """List files in a vault folder, excluding .gitkeep.

    Args:
        folder: Vault folder to list.
        extension: File extension to filter (default ".md").

    Returns:
        List of file paths, sorted by modification time (newest first).
    """
    if not folder.exists():
        return []

    files = [
        f for f in folder.iterdir()
        if f.is_file() and f.suffix == extension and f.name != ".gitkeep"
    ]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)


def count_items(folder: Path) -> int:
    """Count .md files in a vault folder (excluding .gitkeep)."""
    return len(list_folder(folder))


def read_vault_file(file_path: Path) -> tuple[dict[str, str], str]:
    """Read a vault file and return parsed frontmatter + body.

    Args:
        file_path: Path to the .md file.

    Returns:
        Tuple of (frontmatter_dict, body_string).
    """
    content = file_path.read_text(encoding="utf-8")
    return parse_frontmatter(content)


def create_vault_file(
    folder: Path,
    filename: str,
    body: str,
    actor: str = "junior_huzair",
    **frontmatter_fields: str,
) -> Path:
    """Create a new .md file in a vault folder with frontmatter.

    Args:
        folder: Target vault folder.
        filename: Name for the file (without path).
        body: Markdown body content.
        actor: Who is creating the file.
        **frontmatter_fields: Key-value pairs for YAML frontmatter.

    Returns:
        Path to the created file.
    """
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / filename

    # Build frontmatter
    fm_lines = ["---"]
    for key, value in frontmatter_fields.items():
        fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    content = "\n".join(fm_lines) + "\n\n" + body

    file_path.write_text(content, encoding="utf-8")

    log_action(
        action_type="file_created",
        actor=actor,
        target=str(file_path),
        parameters={"folder": folder.name, "filename": filename},
    )

    return file_path
