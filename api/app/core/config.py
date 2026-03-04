from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="dev", alias="APP_ENV")
    api_v1_prefix: str = Field(default="/v1", alias="API_V1_PREFIX")

    postgres_dsn: str = Field(default="postgresql://postgres:postgres@localhost:5432/mailops", alias="POSTGRES_DSN")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    contract_version: str = Field(default="1.0.0", alias="SKILL_CONTRACT_VERSION")
    compatibility_window_days: int = Field(default=180, alias="COMPATIBILITY_WINDOW_DAYS")


settings = Settings()
