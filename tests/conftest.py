"""Test setup. Tests run against a real MariaDB database, not mocks, because most of what
they check (locks, constraints, transactions) lives in the database."""

import itertools
import os
import secrets
from collections.abc import Callable
from dataclasses import dataclass

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

# Must be set before the settings are first read. Environment variables beat the .env file.
os.environ["DB_NAME"] = os.environ.get("TEST_DB_NAME", "class_booking_test")
os.environ["ENVIRONMENT"] = "test"
os.environ.setdefault("LOG_LEVEL", "WARNING")

from app.auth.passwords import PasswordHasher
from app.auth.service import hash_token
from app.config import get_settings
from app.db import apply_schema
from app.main import create_app

PASSWORD = "correct-horse-battery-staple"


@dataclass(frozen=True)
class Account:
    id: int
    email: str
    token: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


@pytest.fixture(scope="session")
def app() -> FastAPI:
    settings = get_settings()
    if not settings.db_name.endswith("_test"):
        pytest.exit(f"Tests delete all data; refusing to run against {settings.db_name!r}")
    return create_app(settings)


@pytest.fixture(scope="session")
def engine(app: FastAPI) -> Engine:
    engine: Engine = app.state.engine
    apply_schema(engine)
    return engine


@pytest.fixture(autouse=True)
def empty_database(engine: Engine) -> None:
    with engine.begin() as conn:
        for table in ("bookings", "sessions", "gym_classes", "users"):
            conn.execute(text(f"DELETE FROM {table}"))  # noqa: S608 (constant table names)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def password_hash() -> str:
    return PasswordHasher().hash(PASSWORD)


@pytest.fixture
def make_account(engine: Engine, password_hash: str) -> Callable[..., Account]:
    """Creates a user with a live session. Faster than logging in through the API, which
    the auth tests already cover."""
    numbers = itertools.count(1)

    def make(role: str = "member", credits: int = 5) -> Account:
        email = f"{role}{next(numbers)}@example.com"
        token = secrets.token_urlsafe(32)
        with engine.begin() as conn:
            user_id = conn.execute(
                text(
                    "INSERT INTO users (email, full_name, role, credit_balance, password_hash)"
                    " VALUES (:email, :name, :role, :credits, :hash) RETURNING id"
                ),
                {
                    "email": email,
                    "name": email,
                    "role": role,
                    "credits": credits,
                    "hash": password_hash,
                },
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO sessions (token_hash, user_id, expires_at)"
                    " VALUES (:token_hash, :user_id, UTC_TIMESTAMP(6) + INTERVAL 1 HOUR)"
                ),
                {"token_hash": hash_token(token), "user_id": user_id},
            )
        return Account(id=user_id, email=email, token=token)

    return make


@pytest.fixture
def make_class(engine: Engine) -> Callable[..., int]:
    def make(coach_id: int, capacity: int = 10, starts_in_hours: int = 24) -> int:
        with engine.begin() as conn:
            class_id: int = conn.execute(
                text(
                    "INSERT INTO gym_classes (title, coach_id, starts_at, capacity)"
                    " VALUES ('Test class', :coach_id,"
                    " UTC_TIMESTAMP(6) + INTERVAL :hours HOUR, :capacity) RETURNING id"
                ),
                {"coach_id": coach_id, "hours": starts_in_hours, "capacity": capacity},
            ).scalar_one()
        return class_id

    return make


@pytest.fixture
def credits_of(engine: Engine) -> Callable[[int], int]:
    def read(user_id: int) -> int:
        with engine.connect() as conn:
            balance: int = conn.execute(
                text("SELECT credit_balance FROM users WHERE id = :id"), {"id": user_id}
            ).scalar_one()
        return balance

    return read


@pytest.fixture
def bookings_of(engine: Engine) -> Callable[[int], int]:
    def count(class_id: int) -> int:
        with engine.connect() as conn:
            total: int = conn.execute(
                text("SELECT COUNT(*) FROM bookings WHERE class_id = :id"), {"id": class_id}
            ).scalar_one()
        return total

    return count


@pytest.fixture
def coach(make_account: Callable[..., Account]) -> Account:
    return make_account(role="coach", credits=0)
