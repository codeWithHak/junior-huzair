#!/usr/bin/env python3
"""Verify scaffolding-fastapi skill has required references and examples."""
import os
import sys

def main():
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    refs_dir = os.path.join(skill_dir, "references")
    examples_dir = os.path.join(skill_dir, "examples")

    # Required reference files
    required_refs = [
        "pydantic-settings.md",
        "fastapi-patterns.md",
        "sqlmodel-patterns.md",
        "production-testing.md",
    ]

    # Required example files
    required_examples = [".env.example", "config.py"]

    # Check references
    missing_refs = [
        r for r in required_refs
        if not os.path.isfile(os.path.join(refs_dir, r))
    ]

    # Check examples
    missing_examples = [
        e for e in required_examples
        if not os.path.isfile(os.path.join(examples_dir, e))
    ]

    missing = missing_refs + missing_examples

    if not missing:
        print("✓ scaffolding-fastapi skill ready")
        sys.exit(0)
    else:
        print(f"✗ Missing: {', '.join(missing)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
