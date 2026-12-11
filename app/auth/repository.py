"""SQL for the users and sessions tables.

Values are always passed as bound parameters (:name) and never formatted into the SQL string,
so user input cannot change a query's structure.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from sqlalchemy import Connection, RowMapping, text
from sqlalchemy.exc import IntegrityError

from app.db import is_duplicate_key
from app.errors import ConflictError

Role = Literal["member", "coach", "admin"]


@dataclass(frozen=True)
class User:
    id: int
    email: str
    full_name: str
    role: Role
    credit_balance: int
    # repr=False keeps the hash out of any log line or traceback that prints a User.
    password_hash: str = field(repr=False)


@dataclass(frozen=True)
class CurrentUser:
    """Who is making a request, as resolved from its session token."""

    id: int
    role: Role


def _to_user(row: RowMapping) -> User:
    return User(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
        credit_balance=row["credit_balance"],
        password_hash=row["password_hash"],
    )


class UserRepository:
    def find_by_email(self, conn: Connection, email: str) -> User | None:
        row = (
            conn.execute(
                text(
                    "SELECT id, email, full_name, role, credit_balance, password_hash"
                    " FROM users WHERE email = :email"
                ),
                {"email": email},
            )
            .mappings()
            .first()
        )
        return _to_user(row) if row else None

    def find_by_id(self, conn: Connection, user_id: int) -> User | None:
        row = (
            conn.execute(
                text(
                    "SELECT id, email, full_name, role, credit_balance, password_hash"
                    " FROM users WHERE id = :user_id"
                ),
                {"user_id": user_id},
            )
            .mappings()
            .first()
        )
        return _to_user(row) if row else None

    def create_member(
        self, conn: Connection, email: str, full_name: str, password_hash: str
    ) -> User:
        """Creates an account with the member role. The role is fixed in the SQL, so
        self-registration can never create a coach or an admin."""
        try:
            row = (
                conn.execute(
                    text(
                        "INSERT INTO users (email, full_name, password_hash, role)"
                        " VALUES (:email, :full_name, :password_hash, 'member')"
                        " RETURNING id, email, full_name, role, credit_balance, password_hash"
                    ),
                    {"email": email, "full_name": full_name, "password_hash": password_hash},
                )
                .mappings()
                .one()
            )
        except IntegrityError as error:
            if is_duplicate_key(error):
                # `from None` drops the database error, whose message quotes the email.
                raise ConflictError("EMAIL_TAKEN", "This email is already registered") from None
            raise
        return _to_user(row)


class SessionRepository:
    def create(self, conn: Connection, token_hash: str, user_id: int, ttl_hours: int) -> datetime:
        """Stores a session and returns when it expires (computed by the database clock)."""
        expires_at: datetime = conn.execute(
            text(
                "INSERT INTO sessions (token_hash, user_id, expires_at)"
                " VALUES (:token_hash, :user_id, UTC_TIMESTAMP(6) + INTERVAL :ttl_hours HOUR)"
                " RETURNING expires_at"
            ),
            {"token_hash": token_hash, "user_id": user_id, "ttl_hours": ttl_hours},
        ).scalar_one()
        return expires_at

    def find_user(self, conn: Connection, token_hash: str) -> CurrentUser | None:
        """The user a session belongs to, or None if the session is unknown or has expired."""
        row = (
            conn.execute(
                text(
                    "SELECT u.id, u.role FROM sessions s JOIN users u ON u.id = s.user_id"
                    " WHERE s.token_hash = :token_hash AND s.expires_at > UTC_TIMESTAMP(6)"
                ),
                {"token_hash": token_hash},
            )
            .mappings()
            .first()
        )
        return CurrentUser(id=row["id"], role=row["role"]) if row else None

    def delete(self, conn: Connection, token_hash: str) -> None:
        conn.execute(
            text("DELETE FROM sessions WHERE token_hash = :token_hash"),
            {"token_hash": token_hash},
        )
