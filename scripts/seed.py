"""Replaces the local database's content with demo users and classes.

Usage: uv run python -m scripts.seed
Every demo account uses the password below. It is for local demos only: the script refuses
to run when ENVIRONMENT=production.
"""

import sys

from sqlalchemy import text

from app.auth.passwords import PasswordHasher
from app.config import get_settings
from app.db import create_db_engine

DEMO_PASSWORD = "demo-password-123"

USERS = [
    {"email": "admin@example.com", "full_name": "Ada Admin", "role": "admin", "credits": 0},
    {"email": "coach.anna@example.com", "full_name": "Anna Coach", "role": "coach", "credits": 0},
    {"email": "coach.ben@example.com", "full_name": "Ben Coach", "role": "coach", "credits": 0},
    {"email": "mia@example.com", "full_name": "Mia Member", "role": "member", "credits": 5},
    {"email": "noah@example.com", "full_name": "Noah Member", "role": "member", "credits": 1},
    {"email": "lea@example.com", "full_name": "Lea Member", "role": "member", "credits": 0},
]

CLASSES = [
    {"title": "Morning Yoga", "coach": "coach.anna@example.com", "hours": 20, "capacity": 10},
    {"title": "HIIT", "coach": "coach.ben@example.com", "hours": 26, "capacity": 2},
    {"title": "Spinning", "coach": "coach.anna@example.com", "hours": 50, "capacity": 8},
]


def main() -> None:
    settings = get_settings()
    if settings.environment == "production":
        sys.exit("Refusing to seed a production database.")

    password_hash = PasswordHasher().hash(DEMO_PASSWORD)
    engine = create_db_engine(settings)
    with engine.begin() as conn:
        for table in ("bookings", "sessions", "gym_classes", "users"):
            conn.execute(text(f"DELETE FROM {table}"))  # noqa: S608 (constant table names)
        conn.execute(
            text(
                "INSERT INTO users (email, full_name, role, credit_balance, password_hash)"
                " VALUES (:email, :full_name, :role, :credits, :password_hash)"
            ),
            [{**user, "password_hash": password_hash} for user in USERS],
        )
        conn.execute(
            text(
                "INSERT INTO gym_classes (title, coach_id, starts_at, capacity)"
                " SELECT :title, id, UTC_TIMESTAMP() + INTERVAL :hours HOUR, :capacity"
                " FROM users WHERE email = :coach"
            ),
            CLASSES,
        )
    engine.dispose()
    print(f"Seeded {len(USERS)} users and {len(CLASSES)} classes. Password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
