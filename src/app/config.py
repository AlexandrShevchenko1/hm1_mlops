"""Application configuration utilities."""
from pathlib import Path
from pydantic import BaseSettings


class Settings(BaseSettings):
    """Centralized application settings with sane defaults."""

    data_dir: Path = Path("data")
    datasets_dir: Path = Path("data/datasets")
    models_dir: Path = Path("data/models")
    clearml_project: str = "mlops-homework"
    clearml_task_name: str = "training"

    class Config:
        env_prefix = "APP_"
        env_file = ".env"


def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()

