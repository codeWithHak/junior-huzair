"""
Application configuration using pydantic-settings.

This module provides type-safe configuration management with environment variables
and .env file support.

Usage:
    from app.config import settings

    # Access configuration values
    db_url = settings.database_url
    is_prod = settings.is_production
    debug_mode = settings.debug
"""

from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal, Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and .env file.

    Settings are loaded in this priority order:
    1. Environment variables (highest)
    2. .env file
    3. Default values (lowest)

    Required environment variables:
        DATABASE_URL - PostgreSQL connection string
        AUTH_SERVER_URL - Authentication server URL

    Optional environment variables:
        All other values have sensible defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Ignore unknown environment variables
    )

    # ============================================
    # DATABASE CONFIGURATION
    # ============================================
    database_url: str
    database_pool_size: int = 5
    database_max_overflow: int = 10
    database_echo: bool = False

    @field_validator("database_url", mode="after")
    @classmethod
    def ensure_async_driver(cls, v: str) -> str:
        """Ensure database URL uses async driver."""
        if v.startswith("postgresql://"):
            v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            v = v.replace("sslmode=", "ssl=")
        return v

    # ============================================
    # API CONFIGURATION
    # ============================================
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_title: str = "My FastAPI Application"
    api_version: str = "1.0.0"
    api_docs_enabled: bool = True

    @field_validator("api_port")
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Validate port is in valid range."""
        if not (1 <= v <= 65535):
            raise ValueError("API_PORT must be between 1 and 65535")
        return v

    # ============================================
    # AUTHENTICATION CONFIGURATION
    # ============================================
    auth_server_url: str
    jwt_algorithm: Literal["HS256", "RS256"] = "RS256"
    jwt_secret: Optional[str] = None  # Required for HS256

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, v: Optional[str]) -> Optional[str]:
        """Validate JWT secret for HS256."""
        if v is not None and len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v

    # ============================================
    # CORS CONFIGURATION
    # ============================================
    allowed_origins: str = "http://localhost:3000"
    allowed_credentials: bool = True

    @property
    def cors_origins(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    # ============================================
    # ENVIRONMENT SETTINGS
    # ============================================
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # ============================================
    # OPTIONAL CONFIGURATION
    # ============================================
    # Redis (optional)
    redis_url: Optional[str] = None

    # External API keys
    external_api_key: Optional[str] = None

    # Email configuration (optional)
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None

    # File upload settings
    max_upload_size: int = 10485760  # 10MB
    upload_dir: str = "uploads"

    # Rate limiting
    rate_limit_per_minute: int = 60

    # ============================================
    # COMPUTED PROPERTIES
    # ============================================
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"

    @property
    def is_staging(self) -> bool:
        """Check if running in staging environment."""
        return self.environment == "staging"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def database_url_with_logging(self) -> str:
        """Return database URL with logging enabled in debug mode."""
        return self.database_url.replace(
            "echo=False",
            f"echo={str(self.debug or self.database_echo).lower()}",
        )

    @property
    def should_log_sql(self) -> bool:
        """Determine if SQL queries should be logged."""
        return self.debug or self.database_echo


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    This function uses LRU cache to ensure settings are loaded only once
    during the application lifetime.

    Returns:
        Settings: Application settings instance
    """
    return Settings()


# Global settings instance for easy import
settings = get_settings()


# Example of environment-specific configuration
class DevelopmentSettings(Settings):
    """Development-specific settings overrides."""

    model_config = SettingsConfigDict(
        env_file=".env.development",
        env_file_encoding="utf-8",
    )

    debug: bool = True
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "DEBUG"


class StagingSettings(Settings):
    """Staging-specific settings overrides."""

    model_config = SettingsConfigDict(
        env_file=".env.staging",
        env_file_encoding="utf-8",
    )

    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


class ProductionSettings(Settings):
    """Production-specific settings overrides."""

    model_config = SettingsConfigDict(
        env_file=".env.production",
        env_file_encoding="utf-8",
    )

    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "WARNING"
    api_docs_enabled: bool = False


def load_settings_for_environment(env: str) -> Settings:
    """
    Load settings based on environment.

    Args:
        env: Environment name (development, staging, production)

    Returns:
        Settings: Environment-specific settings instance

    Raises:
        ValueError: If environment is invalid
    """
    settings_map = {
        "development": DevelopmentSettings,
        "staging": StagingSettings,
        "production": ProductionSettings,
    }

    settings_class = settings_map.get(env)
    if settings_class is None:
        raise ValueError(f"Invalid environment: {env}")

    return settings_class()


# Example usage:
if __name__ == "__main__":
    import os

    # Print current settings
    print(f"Current Settings:")
    print(f"  API Title: {settings.api_title}")
    print(f"  API Version: {settings.api_version}")
    print(f"  Environment: {settings.environment}")
    print(f"  Debug: {settings.debug}")
    print(f"  Database URL: {settings.database_url[:30]}...")
    print(f"  CORS Origins: {settings.cors_origins}")

    # Load settings for specific environment
    # os.environ["ENV"] = "production"
    # prod_settings = load_settings_for_environment("production")
    # print(f"\nProduction Settings:")
    # print(f"  API Docs Enabled: {prod_settings.api_docs_enabled}")
