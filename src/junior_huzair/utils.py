"""Shared utilities for Junior Huzair."""

from datetime import datetime, timezone


def timestamp_str() -> str:
    """Return current UTC timestamp as YYYYMMDD_HHMMSS string."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def iso_now() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


def sanitize_filename(name: str) -> str:
    """Sanitize a string for use as a filename.

    Replaces spaces with underscores, removes special characters,
    and truncates to 50 characters.
    """
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
    while "__" in safe:
        safe = safe.replace("__", "_")
    return safe.strip("_")[:50]


def build_frontmatter(**fields: str) -> str:
    """Build YAML frontmatter string from keyword arguments.

    Example:
        build_frontmatter(type="email", status="pending")
        Returns:
            ---
            type: email
            status: pending
            ---
    """
    lines = ["---"]
    for key, value in fields.items():
        lines.append(f"{key}: {value}")
    lines.append("---")
    return "\n".join(lines)


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    """Parse YAML frontmatter from markdown content.

    Args:
        content: Full markdown file content.

    Returns:
        Tuple of (frontmatter_dict, body_content).
        If no frontmatter found, returns ({}, full_content).
    """
    if not content.startswith("---"):
        return {}, content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content

    frontmatter = {}
    for line in parts[1].strip().split("\n"):
        if ":" in line:
            key, _, value = line.partition(":")
            frontmatter[key.strip()] = value.strip()

    body = parts[2].strip()
    return frontmatter, body
