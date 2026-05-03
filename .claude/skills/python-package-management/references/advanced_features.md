# UV Advanced Features and Patterns

This reference covers advanced UV usage patterns, optimization techniques, and specialized workflows.

## Dependency Groups Deep Dive

### Group Types and Usage

**Standard groups** (excluded by default):
```toml
[dependency-groups]
test = ["pytest>=8.0", "pytest-cov"]
docs = ["sphinx", "sphinx-rtd-theme"]
lint = ["ruff>=0.5", "mypy"]
```

**Dev group** (included by default):
```toml
[dependency-groups]
dev = ["pytest", "ruff", "mypy"]
```

### Group Selection Patterns

**Include specific groups**:
```bash
uv sync --group test --group docs
uv run --group test pytest
```

**Exclude dev dependencies** (production):
```bash
uv sync --no-dev
```

**Only specific groups** (excludes project + other groups):
```bash
uv sync --only-group test
```

**All groups**:
```bash
uv sync --all-groups
```

**Precedence rule**: Exclusions always win over inclusions
```bash
uv sync --group test --no-group test  # test excluded
```

## Lockfile Management

### Understanding uv.lock

The lockfile contains:
- Exact versions of all packages (direct + transitive)
- Package hashes for verification
- Platform-specific markers
- Source information (PyPI, Git, local)

### Lock Strategies

**Conservative updates** (default):
```bash
uv lock  # Only updates if pyproject.toml changed
```

**Upgrade specific packages**:
```bash
uv lock --upgrade-package requests
uv lock --upgrade-package "fastapi>=0.110"
```

**Upgrade all packages**:
```bash
uv lock --upgrade
```

**Time-based locking** (reproducible builds):
```bash
uv lock --exclude-newer 2024-12-01
```

**Locked mode** (CI/CD - fail on staleness):
```bash
uv sync --locked
uv run --locked pytest
```

**Frozen mode** (fastest - skip checks):
```bash
uv sync --frozen
uv run --frozen python app.py
```

## Workspace Management

### Creating Workspaces

Workspaces allow multiple related packages in one repository:

```
project/
├── pyproject.toml          # Root with workspace config
├── packages/
│   ├── package-a/
│   │   ├── pyproject.toml
│   │   └── src/package_a/
│   └── package-b/
│       ├── pyproject.toml
│       └── src/package_b/
```

**Root pyproject.toml**:
```toml
[tool.uv.workspace]
members = ["packages/*"]

[tool.uv.sources]
package-a = { workspace = true }
package-b = { workspace = true }
```

**Package dependencies**:
```toml
# In packages/package-b/pyproject.toml
[project]
dependencies = ["package-a"]
```

### Workspace Commands

```bash
uv sync                    # Sync entire workspace
uv sync --package package-a  # Sync specific package
uv run -p package-a python  # Run in package context
```

## Docker Integration

### Optimal Dockerfile Pattern

```dockerfile
# Multi-stage build for minimal image
FROM python:3.12-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Set environment variables
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1

WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies (cached layer)
RUN uv sync --frozen --no-install-project --no-dev

# Copy application code
COPY . .

# Install project
RUN uv sync --frozen --no-dev

# Runtime stage
FROM python:3.12-slim

# Copy environment from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app /app

WORKDIR /app

# Use virtual environment
ENV PATH="/app/.venv/bin:$PATH"

CMD ["python", "-m", "myapp"]
```

### Layer Caching Strategy

1. **Dependencies layer** (changes rarely):
   ```dockerfile
   COPY pyproject.toml uv.lock ./
   RUN uv sync --frozen --no-install-project --no-dev
   ```

2. **Application layer** (changes frequently):
   ```dockerfile
   COPY . .
   RUN uv sync --frozen --no-dev
   ```

### Docker Compose with UV

```yaml
version: '3.8'
services:
  app:
    build: .
    volumes:
      - .:/app
      - uv-cache:/root/.cache/uv
    command: uv run python -m myapp
    
volumes:
  uv-cache:
```

## Script Management

### Inline Script Metadata

**Single-file scripts with dependencies**:
```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = [
#     "requests>=2.31",
#     "rich>=13.0",
# ]
# requires-python = ">=3.12"
# ///

import requests
from rich import print

response = requests.get("https://api.github.com")
print(response.json())
```

**Run script**:
```bash
uv run script.py  # UV creates ephemeral environment
```

**Add dependencies to script**:
```bash
uv add --script script.py pandas
```

## Export Formats

### requirements.txt Export

```bash
# Basic export
uv export --format requirements-txt > requirements.txt

# Without hashes (more readable)
uv export --no-hashes --format requirements-txt > requirements.txt

# Specific groups
uv export --no-dev --format requirements-txt > requirements.txt
```

### Other Formats

```bash
# PEP 751 pylock.toml
uv export --format pylock-toml > pylock.toml

# CycloneDX SBOM
uv export --format cyclonedx1.5 > sbom.json
```

## Performance Optimization

### Global Cache

UV maintains a global cache at `~/.cache/uv/`:
- Shared across all projects
- Deduplicates package downloads
- Significantly speeds up repeated installs

**Cache operations**:
```bash
uv cache dir    # Show cache location
uv cache prune  # Remove unused packages
uv cache clean  # Clear entire cache
```

### Link Modes

**Copy mode** (default, safest):
```bash
uv sync --link-mode=copy
```

**Hardlink mode** (faster, space-efficient):
```bash
uv sync --link-mode=hardlink
```

**Symlink mode** (fastest, risky):
```bash
uv sync --link-mode=symlink
```

⚠️ **Warning**: Symlink mode creates tight coupling with cache. Clearing cache breaks environments.

### Resolution Strategies

**Default** (most compatible):
```bash
uv lock
```

**Lowest compatible versions** (conservative):
```bash
uv lock --resolution=lowest
```

**Direct dependencies only** (fastest resolution):
```bash
uv lock --resolution=lowest-direct
```

## Platform-Specific Resolutions

### Universal Resolutions

Create platform-independent lockfiles:
```bash
uv lock --universal
```

### Platform Markers

```toml
[project.dependencies]
pywin32 = { version = ">=306", markers = "sys_platform == 'win32'" }
```

## Python Version Pinning Strategies

### Exact Version

```
# .python-version
3.12.5
```

### Minor Version

```
# .python-version
3.12
```

### Version Range (pyproject.toml)

```toml
[project]
requires-python = ">=3.11,<3.13"
```

## Tool Installation Patterns

### Global Tools

**Install once, use everywhere**:
```bash
uv tool install ruff
uv tool install black
uv tool install mypy
```

**Update PATH** (automatic):
```bash
uv tool update-shell
```

**Ephemeral execution** (no install):
```bash
uvx ruff check .
uvx pytest
```

### Tool with Specific Version

```bash
uv tool install "ruff==0.5.0"
```

### Editable Tool Install

For development of CLI tools:
```bash
cd ~/projects/mytool
uv tool install -e .
```

## Environment Variables

Key UV environment variables:

```bash
# Behavior
UV_NO_CACHE=1              # Disable cache
UV_LINK_MODE=copy          # Set link mode
UV_COMPILE_BYTECODE=1      # Compile .pyc files

# Paths
UV_CACHE_DIR=/custom/cache # Custom cache location
UV_PYTHON=/usr/bin/python3 # Specific Python

# CI/CD
UV_FROZEN=1                # Frozen mode
UV_LOCKED=1                # Locked mode
UV_NO_SYNC=1               # Skip sync
```

## Troubleshooting Advanced Issues

### Dependency Hell Resolution

**Check dependency tree**:
```bash
uv tree
uv tree --package requests  # Specific package
```

**Find conflicts**:
```bash
uv pip check
```

**Force resolution**:
```bash
uv lock --upgrade
uv sync --reinstall
```

### Build Failures

**Verbose output**:
```bash
uv sync -v
uv sync -vv  # Extra verbose
```

**Disable binary packages** (force source builds):
```bash
uv sync --no-binary :all:
```

**Use specific index**:
```bash
uv sync --index-url https://custom-pypi.org/simple
```

### Network Issues

**Offline mode**:
```bash
uv sync --offline
```

**Custom CA certificates**:
```bash
uv sync --native-tls
```

**Proxy configuration**:
```bash
export HTTPS_PROXY=http://proxy:8080
uv sync
```

## Migration Patterns

### From requirements.txt Workflow

```bash
# 1. Create project structure
uv init .

# 2. Import existing requirements
uv add -r requirements.txt
uv add -r requirements-dev.txt --dev

# 3. Verify
uv tree
uv run pytest
```

### From Poetry

```bash
# Poetry pyproject.toml is compatible
uv sync  # Reads existing [project] section

# Migrate poetry-specific to UV
# [tool.poetry.dependencies] → [project.dependencies]
# [tool.poetry.dev-dependencies] → [dependency-groups] dev
```

### From Pipenv

```bash
# 1. Export Pipenv dependencies
pipenv requirements > requirements.txt
pipenv requirements --dev > requirements-dev.txt

# 2. Create UV project
uv init .
uv add -r requirements.txt
uv add -r requirements-dev.txt --dev
```

## Best Practices Summary

1. **Always commit lockfile**: Essential for reproducibility
2. **Use frozen mode in production**: Prevent unexpected updates
3. **Leverage dependency groups**: Separate concerns clearly
4. **Use UV's auto-sync**: Trust `uv run` over manual activation
5. **Workspace for monorepos**: Keep related packages together
6. **Export for compatibility**: Generate requirements.txt when needed
7. **Cache management**: Prune periodically, never symlink in production
8. **Version pinning**: Pin minor version, let UV handle patches
9. **Docker optimization**: Multi-stage builds with layer caching
10. **Use uvx for tools**: Keep project dependencies clean