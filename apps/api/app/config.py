from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "M.U.V.O.R.N API"
    environment: str = "development"
    cors_origins: str = "http://localhost:5173"
    model_provider: str = "ollama"
    ollama_base_url: str = ""
    ollama_model: str = "qwen2.5:7b"
    model_timeout_seconds: float = 120.0
    database_path: str = "./data/muvorn.sqlite3"
    token_secret: str = ""
    token_ttl_seconds: int = 60 * 60 * 24 * 30
    bootstrap_key: str = ""

    model_config = SettingsConfigDict(env_prefix="MU_", env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
