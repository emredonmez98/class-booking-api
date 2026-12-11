"""Application settings, read from the environment."""

import os
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Each field is read from the environment variable of the same name, e.g. DB_HOST.

    Where the database password comes from, in order of priority:
      1. the DB_PASSWORD environment variable (CI)
      2. a local .env file (development only, git-ignored)
      3. a file named `db_password` in SECRETS_DIR. This is the production path: Vault Agent
         or a Kubernetes secret mounts it into the container, so it never sits in an env var.

    The password is a SecretStr: it prints as '**********' in reprs, logs and tracebacks.
    Its real value is read in exactly one place, app/db.py, to open connections.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # Without this, a config error would print the raw input values, password included.
        hide_input_in_errors=True,
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    db_host: str
    db_port: int = 3306
    db_name: str
    db_user: str
    db_password: SecretStr

    session_ttl_hours: int = Field(default=12, gt=0, le=24 * 30)


@lru_cache
def get_settings() -> Settings:
    return Settings(_secrets_dir=os.environ.get("SECRETS_DIR"))
