#!/usr/bin/env python3
"""
UV Helper Script - Common UV operations and diagnostics

This script provides utilities for UV project management.
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(cmd, check=True):
    """Run a shell command and return result."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            check=check
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout, e.stderr


def check_uv_installed():
    """Check if UV is installed."""
    success, stdout, _ = run_command("uv --version", check=False)
    if success:
        print(f"✓ UV is installed: {stdout.strip()}")
        return True
    else:
        print("✗ UV is not installed")
        print("\nInstall UV with:")
        print("  curl -LsSf https://astral.sh/uv/install.sh | sh")
        return False


def check_project_structure():
    """Check if current directory is a UV project."""
    pyproject = Path("pyproject.toml")
    
    if not pyproject.exists():
        print("✗ Not a UV project (no pyproject.toml)")
        print("\nInitialize with:")
        print("  uv init              # Standard app")
        print("  uv init --package    # Packaged app")
        print("  uv init --lib        # Library")
        return False
    
    print("✓ UV project detected")
    
    # Check for common files
    checks = {
        ".python-version": "Python version pin",
        "uv.lock": "Dependency lockfile",
        ".venv": "Virtual environment"
    }
    
    for filename, description in checks.items():
        path = Path(filename)
        status = "✓" if path.exists() else "○"
        print(f"  {status} {filename:20s} - {description}")
    
    return True


def check_environment_status():
    """Check if environment is in sync."""
    print("\nChecking environment status...")
    
    success, stdout, stderr = run_command("uv sync --dry-run 2>&1", check=False)
    
    if "Already up-to-date" in stdout or "Already up-to-date" in stderr:
        print("✓ Environment is up-to-date")
    else:
        print("⚠ Environment may need sync")
        print("\nRun: uv sync")


def show_dependencies():
    """Show dependency tree."""
    print("\nDependency tree:")
    success, stdout, _ = run_command("uv tree", check=False)
    if success:
        print(stdout)
    else:
        print("Failed to generate dependency tree")


def show_outdated():
    """Show packages that can be upgraded."""
    print("\nChecking for updates...")
    print("(Note: UV doesn't have direct 'outdated' command)")
    print("\nTo upgrade packages:")
    print("  uv lock --upgrade                  # Upgrade all")
    print("  uv lock --upgrade-package requests # Upgrade specific")


def diagnose_project():
    """Run full project diagnostics."""
    print("=" * 60)
    print("UV Project Diagnostics")
    print("=" * 60)
    
    if not check_uv_installed():
        return
    
    print()
    if not check_project_structure():
        return
    
    check_environment_status()
    
    # Show Python version
    print("\nPython version:")
    success, stdout, _ = run_command("uv run python --version", check=False)
    if success:
        print(f"  {stdout.strip()}")
    
    # Show installed packages count
    success, stdout, _ = run_command("uv pip list", check=False)
    if success:
        package_count = len(stdout.strip().split('\n')) - 2  # Exclude header
        print(f"\nInstalled packages: {package_count}")


def quick_setup():
    """Quick project setup guide."""
    print("Quick UV Project Setup:")
    print()
    print("1. Create new project:")
    print("   uv init --package myproject")
    print("   cd myproject")
    print()
    print("2. Add dependencies:")
    print("   uv add requests fastapi")
    print("   uv add --dev pytest ruff")
    print()
    print("3. Run code:")
    print("   uv run python main.py")
    print("   uv run pytest")
    print()
    print("4. Version control:")
    print("   git add pyproject.toml uv.lock")
    print("   git commit -m 'Initialize project'")


def show_help():
    """Show help message."""
    print("UV Helper Script")
    print()
    print("Usage: python uv_helper.py [command]")
    print()
    print("Commands:")
    print("  diagnose    - Run full project diagnostics")
    print("  deps        - Show dependency tree")
    print("  outdated    - Check for package updates")
    print("  setup       - Show quick setup guide")
    print("  help        - Show this help message")
    print()
    print("No command runs diagnostics by default")


def main():
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "help":
            show_help()
        elif command == "diagnose":
            diagnose_project()
        elif command == "deps":
            if check_uv_installed() and check_project_structure():
                show_dependencies()
        elif command == "outdated":
            if check_uv_installed() and check_project_structure():
                show_outdated()
        elif command == "setup":
            quick_setup()
        else:
            print(f"Unknown command: {command}")
            print()
            show_help()
    else:
        diagnose_project()


if __name__ == "__main__":
    main()