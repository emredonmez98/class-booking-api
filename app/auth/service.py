"""Registration, login and the session check that runs on every protected request."""

import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Engine

from app.auth.passwords import PasswordHasher
from app.auth.repository import CurrentUser, SessionRepository, User, UserRepository
from app.errors import NotFoundError, UnauthorizedError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LoginResult:
    token: str
    expires_at: datetime
    user: User


class AuthService:
    def __init__(
        self,
        engine: Engine,
        users: UserRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher,
        session_ttl_hours: int,
    ) -> None:
        self._engine = engine
        self._users = users
        self._sessions = sessions
        self._hasher = hasher
        self._session_ttl_hours = session_ttl_hours
        # Used when the email is unknown, so a failed login runs the same slow hash check
        # either way and response times do not reveal which emails have an account.
        self._dummy_hash = hasher.hash(secrets.token_urlsafe())

    def register(self, email: str, full_name: str, password: str) -> User:
        password_hash = self._hasher.hash(password)
        with self._engine.begin() as conn:
            user = self._users.create_member(conn, email, full_name, password_hash)
        logger.info("Member registered", extra={"user_id": user.id})
        return user

    def login(self, email: str, password: str) -> LoginResult:
        with self._engine.connect() as conn:
            user = self._users.find_by_email(conn, email)
        # The connection is back in the pool before the deliberately slow hash check runs.
        password_hash = user.password_hash if user else self._dummy_hash
        password_matches = self._hasher.verify(password_hash, password)

        if user is None or not password_matches:
            # Logged by user id, never by email (personal data). Unknown emails have no id.
            logger.warning("Login failed", extra={"user_id": user.id if user else None})
            # The same message for both cases, so it does not reveal which emails exist.
            raise UnauthorizedError("INVALID_CREDENTIALS", "Invalid email or password")

        token = secrets.token_urlsafe(32)  # 256 bits from the operating system's secure RNG
        with self._engine.begin() as conn:
            expires_at = self._sessions.create(
                conn, hash_token(token), user.id, self._session_ttl_hours
            )
        logger.info("Login succeeded", extra={"user_id": user.id})
        return LoginResult(token=token, expires_at=expires_at, user=user)

    def authenticate(self, token: str) -> CurrentUser | None:
        """Maps a bearer token to its user, or None if the token is unknown or expired."""
        with self._engine.connect() as conn:
            return self._sessions.find_user(conn, hash_token(token))

    def logout(self, token: str) -> None:
        with self._engine.begin() as conn:
            self._sessions.delete(conn, hash_token(token))

    def get_user(self, user_id: int) -> User:
        with self._engine.connect() as conn:
            user = self._users.find_by_id(conn, user_id)
        if user is None:
            raise NotFoundError("USER_NOT_FOUND", "User not found")
        return user


def hash_token(token: str) -> str:
    """Sessions are stored under this hash, so a leaked sessions table cannot be used to log in.
    A fast hash is enough: the token is 256 random bits, not a guessable password."""
    return hashlib.sha256(token.encode()).hexdigest()
