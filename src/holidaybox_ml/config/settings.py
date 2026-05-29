from __future__ import annotations

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_base_dir() -> Path:
    return Path.cwd()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_dir: Path = Field(default_factory=_default_base_dir)

    pg_conn: str = ""
    data_source: str = "huggingface"
    hf_dataset_repo: str = "large-traversaal/Walmart-sales"
    hf_dataset_revision: str = "main"
    hf_sales_tables: list[str] = ["train", "stores", "features", "test"]
    pg_schema: str = "public"

    redis_url: str = "redis://localhost:6379/0"
    jwt_algorithm: str = "HS256"
    jwt_secret_key: str
    jwt_access_token_expire_minutes: int = 10
    jwt_refresh_token_expire_days: int = 7
    auth_username: str
    auth_password: str

    horizon_weeks: int = 1

    @property
    def data_dir(self) -> Path:
        return self.base_dir / "data"

    @property
    def raw_data_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_data_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def snapshots_dir(self) -> Path:
        return self.data_dir / "snapshots"

    @property
    def artifacts_dir(self) -> Path:
        return self.base_dir / "artifacts"

    @property
    def model_dir(self) -> Path:
        return self.artifacts_dir / "models"

    @property
    def model_latest_dir(self) -> Path:
        return self.model_dir / "latest"

    @property
    def forecast_dir(self) -> Path:
        return self.artifacts_dir / "forecasts"

    @property
    def metrics_dir(self) -> Path:
        return self.artifacts_dir / "metrics"

    @property
    def logs_dir(self) -> Path:
        return self.artifacts_dir / "logs"

    @property
    def database_path(self) -> Path:
        """Path to the SQLite database file."""
        return self.data_dir / "app.sqlite3"

    @property
    def database_url(self) -> str:
        if self.pg_conn:
            return self.pg_conn
        return f"sqlite:///{self.database_path}"


settings = Settings()
