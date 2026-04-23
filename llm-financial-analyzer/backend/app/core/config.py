from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- App --
    SECRET_KEY: str = "change-me-in-production"
    DEBUG: bool = False
    BACKEND_PORT: int = 8000
    FRONTEND_PORT: int = 3000

    # -- Database --
    DATABASE_URL: str = "postgresql://user:password@db:5432/finanalyzer"

    # -- OpenAI --
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    # -- Anthropic Claude --
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # -- Google Gemini --
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-pro"

    # -- Qwen (DashScope) --
    QWEN_API_KEY: str = ""
    QWEN_MODEL: str = "qwen-plus"
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    # -- DeepSeek --
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # -- Zhipu GLM --
    ZHIPU_API_KEY: str = ""
    ZHIPU_MODEL: str = "glm-4-plus"
    # -- AlphaVantage --
    ALPHA_VANTAGE_API_KEY: str = ""
    # -- Baidu ERNIE --
    ERNIE_API_KEY: str = ""
    ERNIE_SECRET_KEY: str = ""
    ERNIE_MODEL: str = "ernie-4.0-8k"

    # -- Timeout (seconds) --
    REQUEST_TIMEOUT: int = 120

settings = Settings()
