from functools import lru_cache
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.db_url import sanitize_postgres_async_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(
        ...,
        description="PostgreSQL URL; normalized for postgresql+asyncpg.",
    )
    database_use_ssl: bool = Field(
        default=False,
        description="Set from URL/host (Neon); use connect_args['ssl'], not query string.",
    )
    secret_key: str = Field(
        default="dev-insecure-secret-key-change-me!!", min_length=16
    )
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3000"

    @model_validator(mode="after")
    def sanitize_database_connection(self) -> Self:
        clean, use_ssl = sanitize_postgres_async_url(self.database_url)
        self.database_url = clean
        self.database_use_ssl = use_ssl
        return self

    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
