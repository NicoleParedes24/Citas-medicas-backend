from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: SecretStr
    access_token_expire_minutes: int = 60
    iva_rate: float = 0.15
    admin_username: str | None = None
    admin_email: str | None = None
    admin_password: SecretStr | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def usar_driver_psycopg2(cls, value: str) -> str:
        # Neon entrega normalmente postgresql://; este proyecto instala psycopg2-binary.
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg2://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg2://", 1)
        return value

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
