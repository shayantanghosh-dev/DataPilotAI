from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    # Application
    app_name: str = "DataPilot AI"
    app_version: str = "0.1.0"
    app_env: Literal["development", "testing", "production"] = "development"
    debug: bool = False

    # Server
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # Generative AI
    google_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-2.5-flash"

    # Dataset configuration
    max_upload_size_mb: int = Field(default=25, gt=0)

    # PostgreSQL
    db_host: str = "localhost"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "datapilot_ai"
    db_user: str = "datapilot_user"
    db_password: SecretStr = SecretStr("")
    metadata_backend: Literal["postgresql", "sqlite"] = "postgresql"
    sqlite_path: Path = Path("data/processed/metadata.sqlite3")

    # Single-user hosted workspace, not a multi-tenant SaaS.
    hosted_ui: bool = False
    workspace_password: SecretStr = SecretStr("")

    # DuckDB
    duckdb_path: Path = Path("data/processed/datapilot.duckdb")

    # Frontend
    frontend_url: str = "http://localhost:5173"

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    @model_validator(mode="after")
    def validate_database_password(self):
        if (
            self.metadata_backend == "postgresql"
            and not self.db_password.get_secret_value()
        ):
            raise ValueError("Set DB_PASSWORD for PostgreSQL")
        return self

    @property
    def database_url(self) -> URL:
        if self.metadata_backend == "sqlite":
            return URL.create("sqlite", database=str(BASE_DIR / self.sqlite_path))
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @property
    def upload_dir(self) -> Path:
        return BASE_DIR / "data" / "uploads"

    @property
    def processed_dir(self) -> Path:
        return BASE_DIR / "data" / "processed"

    @property
    def reports_dir(self) -> Path:
        return BASE_DIR / "reports"

    @property
    def analytics_database_path(self) -> Path:
        return BASE_DIR / self.duckdb_path

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
