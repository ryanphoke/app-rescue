"""Configuration is read from environment variables only.

Locally the values come from docker-compose / a .env file. In AWS, ECS injects
them from Secrets Manager at container start, so no secret ever lives in the
code, the image or the task definition.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from urllib.parse import quote_plus

REQUIRED_SETTINGS = ("SECRET_KEY", "API_KEY", "SQLALCHEMY_DATABASE_URI")


class ConfigError(RuntimeError):
    """Raised at startup when required configuration is missing."""


def database_url(env: Mapping[str, str]) -> str | None:
    """Build a SQLAlchemy URL from DATABASE_URL or the discrete DB_* variables.

    The discrete form exists because RDS hands us the password as a separate
    Secrets Manager value; it may contain characters that need URL-quoting.
    """
    url = env.get("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    host = env.get("DB_HOST")
    if not host:
        return None
    user = quote_plus(env.get("DB_USER", "postgres"))
    password = quote_plus(env.get("DB_PASSWORD", ""))
    port = env.get("DB_PORT", "5432")
    name = env.get("DB_NAME", "inventory")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{name}"


def load_settings(env: Mapping[str, str] | None = None) -> dict:
    env = os.environ if env is None else env
    return {
        "APP_ENV": env.get("APP_ENV", "development"),
        "SECRET_KEY": env.get("SECRET_KEY"),
        "API_KEY": env.get("API_KEY"),
        "SQLALCHEMY_DATABASE_URI": database_url(env),
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "LOG_LEVEL": env.get("LOG_LEVEL", "INFO").upper(),
        "APP_VERSION": env.get("APP_VERSION", "dev"),
    }


def validate(settings: Mapping) -> None:
    missing = [key for key in REQUIRED_SETTINGS if not settings.get(key)]
    if missing:
        raise ConfigError(
            "Missing required configuration: "
            + ", ".join(missing)
            + ". See .env.example."
        )
