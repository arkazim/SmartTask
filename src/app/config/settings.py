from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    # App
    APP_NAME: str = "SmartTask API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # OTP
    OTP_EXPIRE_MINUTES: int = 5

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Email
    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_FROM_EMAIL: str
    SMTP_FROM_NAME: str = "SmartTask"
    SMTP_USE_TLS: bool = True

    # db Backup
    DATABASE_SYNC_URL: str
    BACKUP_S3_BUCKET: str
    BACKUP_DIR: str = "/tmp/smarttask_backups"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


# Cached singleton so we don't re-read/re-validate .env on every import
from functools import lru_cache


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()