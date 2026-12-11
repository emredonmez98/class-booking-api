"""Types shared by the API schemas of every module."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator


def _as_utc(value: datetime) -> datetime:
    # MariaDB DATETIME has no time zone and every value we store is UTC. Saying so makes the
    # API return "2026-12-14T08:00:00Z" instead of a time the client could misread as local.
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


UtcDateTime = Annotated[datetime, AfterValidator(_as_utc)]
