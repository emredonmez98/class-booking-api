"""Where the database password comes from, and what stays out of the logs."""

import json
import logging
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.logging_setup import JsonFormatter

REQUIRED = {"DB_HOST": "db", "DB_NAME": "app", "DB_USER": "app"}


def test_password_is_read_from_the_secrets_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in REQUIRED.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    (tmp_path / "db_password").write_text("from-vault\n")

    settings = Settings(_env_file=None, _secrets_dir=tmp_path)

    assert settings.db_password.get_secret_value() == "from-vault"


def test_password_is_masked_in_reprs_and_config_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_PASSWORD", "super-secret-value")
    monkeypatch.setenv("DB_PORT", "not-a-number")
    for name, value in REQUIRED.items():
        monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert "super-secret-value" not in str(error.value)

    monkeypatch.setenv("DB_PORT", "3306")
    assert "super-secret-value" not in repr(Settings(_env_file=None))


def test_log_lines_redact_sensitive_fields() -> None:
    record = logging.makeLogRecord(
        {"msg": "Login failed", "levelname": "WARNING", "user_id": 7, "password": "hunter2"}
    )

    line = json.loads(JsonFormatter().format(record))

    assert line["user_id"] == 7
    assert line["password"] == "[REDACTED]"
