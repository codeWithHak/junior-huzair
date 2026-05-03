# Advanced Pydantic Settings Patterns

## 1. Using Environment Prefixes
Prevent collisions with other apps on the same machine.
```python
model_config = SettingsConfigDict(env_prefix="PROD_")
# Looks for PROD_API_KEY instead of API_KEY
```

## 2. Nested Settings (The Delimiter)
Organize your DB, Auth, and API settings into sub-models.
```python
class DatabaseSettings(BaseModel):
    url: str

class Settings(BaseSettings):
    db: DatabaseSettings
    model_config = SettingsConfigDict(env_nested_delimiter="__")

# Reads from DB__URL environment variable
```

## 3. Secret Masking
Use SecretStr to prevent accidental logging of sensitive keys.
```python
from pydantic import SecretStr
class Settings(BaseSettings):
    api_key: SecretStr

# print(settings.api_key) -> '**********'
# print(settings.api_key.get_secret_value()) -> 'real-key'
```
