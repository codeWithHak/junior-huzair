# Pydantic Settings & .env Management

Type-safe configuration management using pydantic-settings with environment variables and .env files.

## Quick Start

```bash
# Install
uv add pydantic-settings

# Create .env file
cat > .env << 'EOF'
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/mydb
API_PORT=8000
DEBUG=false
EOF
```

```python
# config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    api_port: int = 8000
    debug: bool = False

settings = Settings()

print(settings.database_url)  # From .env
```

---

## Core Patterns

### 1. Basic Settings Class

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings with auto-loading from env vars."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # API_PORT = api_port
        extra="ignore",  # Ignore unknown env vars
    )

    # Required fields - will raise ValidationError if not set
    database_url: str

    # Optional with defaults
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

settings = Settings()
```

### 2. Environment Variable Loading Order

Pydantic Settings loads in this order:

1. Environment variables (highest priority)
2. `.env` file
3. `.env.local` file
4. `.env.<environment>` file (e.g., `.env.production`)
5. Default values in class (lowest priority)

```python
import os

# Set environment variable (overrides .env)
os.environ["DATABASE_URL"] = "postgresql+asyncpg://prod-db:5432/db"

settings = Settings()
# settings.database_url == "postgresql+asyncpg://prod-db:5432/db"
```

### 3. Environment Prefixes

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MYAPP_",  # All env vars must start with MYAPP_
        env_file=".env",
    )

    # Loaded from MYAPP_DATABASE_URL
    database_url: str

    # Loaded from MYAPP_API_PORT
    api_port: int = 8000

# .env file:
# MYAPP_DATABASE_URL=postgresql+asyncpg://localhost/mydb
# MYAPP_API_PORT=9000
```

### 4. Type Conversion and Validation

```python
from pydantic import field_validator
from typing import Literal

class Settings(BaseSettings):
    # Auto-converts string to int
    port: int = 8000

    # Auto-converts to bool (true/false, yes/no, 1/0)
    debug: bool = False

    # Literal values
    environment: Literal["development", "staging", "production"] = "development"

    # List from comma-separated string
    origins: str = "http://localhost:3000,http://localhost:3001"

    @field_validator("origins", mode="after")
    @classmethod
    def parse_origins(cls, v: str) -> list[str]:
        return [o.strip() for o in v.split(",")]

    @field_validator("port")
    @classmethod
    def validate_port(cls, v: int) -> int:
        if not (1 <= v <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        return v
```

### 5. Aliases for Different Environment Variable Names

```python
from pydantic import Field

class Settings(BaseSettings):
    # Field name: db_url
    # Env var name: DATABASE_URL
    database_url: str = Field(alias="DATABASE_URL")

    # Field name: app_port
    # Env var name: API_PORT (with prefix)
    app_port: int = Field(alias="API_PORT", default=8000)
```

### 6. Nested Settings

```python
from pydantic_settings import BaseSettings

class DatabaseSettings(BaseSettings):
    url: str
    pool_size: int = 5
    max_overflow: int = 10

class RedisSettings(BaseSettings):
    url: str = "redis://localhost:6379"
    max_connections: int = 10

class Settings(BaseSettings):
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()

# Access nested values:
# settings.database.url
# settings.redis.max_connections
```

### 7. Computed Properties

```python
class Settings(BaseSettings):
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def log_level(self) -> str:
        return "DEBUG" if self.debug else "INFO"

    @property
    def cors_origins(self) -> list[str]:
        if self.is_production:
            return ["https://myapp.com"]
        return ["http://localhost:3000", "http://localhost:5173"]
```

### 8. Secret Values

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[".env", ".secrets"],  # Load from both files
        env_file_encoding="utf-8",
    )

    # Secrets should be in .secrets (gitignored)
    api_key: str
    jwt_secret: str

    @property
    def is_secure(self) -> bool:
        return len(self.jwt_secret) >= 32

# .secrets (gitignore this):
# API_KEY=your_api_key_here
# JWT_SECRET=your_super_secret_jwt_key_at_least_32_chars
```

---

## .env File Management

### .env Template (.env.example)

```env
# Database Configuration
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/mydb
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_TITLE=My API
API_VERSION=1.0.0

# Authentication
AUTH_SERVER_URL=http://localhost:3001
JWT_ALGORITHM=RS256
# JWT_SECRET=your-secret-key-here  # Only for HS256

# CORS
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001
ALLOWED_CREDENTIALS=true

# Environment
ENVIRONMENT=development
DEBUG=false
LOG_LEVEL=INFO
```

### Multiple Environment Files

```bash
# .env.development
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/mydb_dev
DEBUG=true
LOG_LEVEL=DEBUG

# .env.staging
DATABASE_URL=postgresql+asyncpg://user:pass@staging-db:5432/mydb_stg
DEBUG=false
LOG_LEVEL=INFO

# .env.production
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db:5432/mydb
DEBUG=false
LOG_LEVEL=WARNING
```

```python
# Load environment-specific config
import os

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=f".env.{os.getenv('ENV', 'development')}",
    )
    # ... settings
```

### Docker Compose Integration

```yaml
# docker-compose.yml
services:
  api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
      - .env.production
    environment:
      - ENV=production
```

---

## Advanced Patterns

### 1. Three-Mode Authentication

```python
class Settings(BaseSettings):
    api_url: str = "http://localhost:8000"
    dev_mode: bool = False
    service_token: str | None = None  # M2M token

def get_headers(user_id: str, access_token: str | None = None) -> dict:
    headers = {}

    if settings.service_token:
        # Mode 1: Service-to-service (M2M)
        headers["Authorization"] = f"Bearer {settings.service_token}"
        headers["X-User-ID"] = user_id
    elif access_token:
        # Mode 2: Forward user JWT
        headers["Authorization"] = f"Bearer {access_token}"
    elif settings.dev_mode:
        # Mode 3: Development bypass
        headers["X-User-ID"] = user_id
    else:
        raise ValueError("No authentication method available")

    return headers
```

### 2. Database URL Transformation

```python
class Settings(BaseSettings):
    database_url: str

    @field_validator("database_url", mode="after")
    @classmethod
    def ensure_async_driver(cls, v: str) -> str:
        """Convert sync postgresql:// to async postgresql+asyncpg://"""
        if v.startswith("postgresql://"):
            v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            v = v.replace("sslmode=", "ssl=")
        return v
```

### 3. Settings Singleton Pattern

```python
from typing import ClassVar

class Settings(BaseSettings):
    _instance: ClassVar["Settings | None"] = None

    database_url: str
    debug: bool = False

    def __new__(cls) -> "Settings":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def reload(self) -> None:
        """Reload settings from environment."""
        self._instance = None
        return Settings()

# Usage
settings = Settings()
settings.reload()  # Reload from env vars
```

### 4. Settings Validation on Startup

```python
class Settings(BaseSettings):
    database_url: str
    jwt_secret: str | None = None

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v.startswith("postgresql"):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
        return v

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, v: str | None) -> str | None:
        if v and len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v

# In main.py
try:
    settings = Settings()
except ValidationError as e:
    print(f"Configuration error: {e}")
    sys.exit(1)
```

---

## Testing with Settings

### Override Settings in Tests

```python
# tests/conftest.py
import pytest
from app.config import Settings

@pytest.fixture
def test_settings():
    """Test settings with in-memory database."""
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        debug=True,
    )

@pytest.fixture
def app(test_settings):
    """Create FastAPI app with test settings."""
    from app.main import create_app
    return create_app(settings=test_settings)
```

### Mock Environment Variables

```python
# tests/test_config.py
import os
from app.config import Settings

def test_settings_with_env_override(monkeypatch):
    # Override environment variables
    monkeypatch.setenv("DATABASE_URL", "postgresql://test-db/test")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings()

    assert settings.database_url == "postgresql://test-db/test"
    assert settings.debug is True
```

---

## Best Practices

### 1. Always Provide .env.example

```env
# Copy this to .env and fill in the values
cp .env.example .env
```

### 2. Use .gitignore for Sensitive Files

```gitignore
# Environment files
.env
.env.local
.env.*.local
.secrets

# Only commit .env.example
.env.example
```

### 3. Type Hints for IDE Support

```python
from typing import Literal

class Settings(BaseSettings):
    environment: Literal["development", "staging", "production"]
    # IDE will suggest valid values
```

### 4. Document Required Environment Variables

```python
class Settings(BaseSettings):
    """
    Application settings.

    Required environment variables:
        DATABASE_URL: PostgreSQL connection string
        AUTH_SERVER_URL: Auth server URL for JWKS

    Optional environment variables:
        DEBUG: Enable debug mode (default: false)
        API_PORT: API server port (default: 8000)
    """
    database_url: str
    auth_server_url: str
    debug: bool = False
```

### 5. Use Secrets Management in Production

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        # In production, load from secrets manager instead
    )

    # AWS Secrets Manager / HashiCorp Vault
    # Inject these as env vars in production
    database_password: str
    jwt_secret: str
```

---

## Common Pitfalls

### 1. Case Sensitivity

```python
# Wrong
class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=True)
    api_port: int  # Requires API_PORT, not api_port

# Correct
class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=False)
    api_port: int  # Works with API_PORT, api_port, Api_Port
```

### 2. Type Conversion Errors

```python
# .env
# DEBUG=yes  # "yes" is not a valid bool in Python

class Settings(BaseSettings):
    debug: bool = False

# Will raise ValidationError
# Valid bool values: true, false, 1, 0, yes, no, on, off
```

### 3. Not Handling Missing Values

```python
# Wrong - will crash on import
class Settings(BaseSettings):
    database_url: str  # Required, no default

settings = Settings()  # ValidationError if DATABASE_URL not set

# Correct - provide default or handle in main.py
class Settings(BaseSettings):
    database_url: str = "sqlite:///default.db"
```

### 4. Committing .env Files

```bash
# Wrong - committing actual .env with secrets
git add .env
git commit -m "Add config"

# Correct - only commit template
git add .env.example
git commit -m "Add env template"
```

---

## Integration with FastAPI

```python
# app/main.py
from fastapi import FastAPI
from app.config import settings

# Access settings globally
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    debug=settings.debug,
)

# Use in routes
@app.get("/info")
async def info():
    return {
        "environment": settings.environment,
        "version": settings.api_version,
    }
```

```python
# app/database.py
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import settings

# Use settings for configuration
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database_pool_size,
    echo=settings.debug,
)
```

## References

- [pydantic-settings Documentation](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [FastAPI Settings](https://fastapi.tiangolo.com/advanced/settings/)
