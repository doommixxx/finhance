from pydantic_settings import BaseSettings
from typing import List
from pydantic import Field, field_validator
from pathlib import Path


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://username:password@localhost:5432/finhance_db"
    )

    # Security
    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=180)

    @field_validator("SECRET_KEY")
    @classmethod
    def check_secret(cls, value):
        if value.startswith("your-") or not value.strip():
            raise ValueError("Задайте случайный SECRET_KEY в .env")
        return value

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Environment
    ENVIRONMENT: str = "development"

    class Config:
        env_file = Path(__file__).resolve().parents[2] / ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        hide_input_in_errors = True


settings = Settings()
