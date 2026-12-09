from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://pulse:pulse_local_dev_password@db:5432/quarks_pulse"
    admin_api_key: str = "quarks_local_admin_key"

    # Scheduling & startup
    seed_on_empty: bool = True
    enable_scheduler: bool = True
    ingest_cron_hour: int = 2
    ingest_cron_minute: int = 0
    ingest_timezone: str = "Asia/Kolkata"
    max_new_sources_per_run: int = 5

    # Gemini API
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"

    # Storage backend ("local" or "r2")
    storage_backend: str = "local"
    local_media_dir: str = "/data/media"
    local_media_public_prefix: str = "/media"

    # Cloudflare R2
    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket_name: str = "quarks-pulse-media"
    r2_public_url: str = ""

    @property
    def psycopg_dsn(self) -> str:
        if self.database_url.startswith("postgresql+psycopg://"):
            return self.database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        return self.database_url


settings = WorkerSettings()
