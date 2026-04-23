"""BFF Gateway configuration.

The BFF has NO access to LLM API keys or database credentials.
It only knows how to reach the serverless function layer and sign requests.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class BFFSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- Gateway --
    BFF_PORT: int = 8000
    FUNCTION_BASE_URL: str = "http://127.0.0.1:9000"
    FUNCTION_SECRET: str = "fsag-hmac-change-me-to-a-long-random-string"
    FUNCTION_TIMEOUT: float = 120.0

    # -- Security --
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 20
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # -- App --
    DEBUG: bool = False


settings = BFFSettings()
