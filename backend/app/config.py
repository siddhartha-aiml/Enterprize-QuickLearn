from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://pulse:pulse_local_dev_password@db:5432/quarks_pulse"
    admin_api_key: str = "quarks_local_admin_key"
    worker_internal_url: str = "http://worker:8001"
    cors_origins: str = "*"

    @property
    def psycopg_dsn(self) -> str:
        # Normalize SQLAlchemy-style URLs to native psycopg DSN
        if self.database_url.startswith("postgresql+psycopg://"):
            return self.database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        return self.database_url


settings = Settings()
