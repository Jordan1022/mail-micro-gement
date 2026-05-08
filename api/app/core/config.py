from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="dev", alias="APP_ENV")
    api_v1_prefix: str = Field(default="/v1", alias="API_V1_PREFIX")

    postgres_dsn: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/mailops", alias="POSTGRES_DSN"
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    contract_version: str = Field(default="1.2.0", alias="SKILL_CONTRACT_VERSION")
    compatibility_window_days: int = Field(default=180, alias="COMPATIBILITY_WINDOW_DAYS")
    sqlite_db_path: str = Field(default=".data/mail-manager.sqlite3", alias="SQLITE_DB_PATH")

    gws_binary: str = Field(default="gws", alias="GWS_BINARY")
    gws_account: str | None = Field(default=None, alias="GWS_ACCOUNT")
    gws_timeout_seconds: int = Field(default=30, ge=1, le=300, alias="GWS_TIMEOUT_SECONDS")
    gmail_user_id: str = Field(default="me", alias="GMAIL_USER_ID")

    preview_max_results: int = Field(default=500, ge=1, le=5000, alias="PREVIEW_MAX_RESULTS")
    execute_max_results: int = Field(default=1000, ge=1, le=5000, alias="EXECUTE_MAX_RESULTS")
    beta_max_execute_messages: int = Field(default=500, ge=1, le=5000, alias="BETA_MAX_EXECUTE_MESSAGES")
    preview_ttl_minutes: int = Field(default=30, ge=1, le=1440, alias="PREVIEW_TTL_MINUTES")
    inbox_capacity_message_baseline: int = Field(
        default=50_000, ge=1000, alias="INBOX_CAPACITY_MESSAGE_BASELINE"
    )
    destructive_confirmation_token: str = Field(
        default="CONFIRM", alias="DESTRUCTIVE_CONFIRMATION_TOKEN"
    )
    enable_permanent_delete: bool = Field(default=False, alias="ENABLE_PERMANENT_DELETE")
    protected_senders_csv: str = Field(default="", alias="PROTECTED_SENDERS")

    @property
    def protected_senders(self) -> set[str]:
        return {
            sender.strip().lower()
            for sender in self.protected_senders_csv.split(",")
            if sender.strip()
        }


settings = Settings()
