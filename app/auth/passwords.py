"""Password hashing with Argon2id, OWASP's first choice for storing passwords."""

from argon2 import PasswordHasher as Argon2
from argon2.exceptions import VerifyMismatchError


class PasswordHasher:
    def __init__(self) -> None:
        # argon2-cffi's defaults are RFC 9106's low-memory profile (64 MiB, 3 passes).
        # A random salt is generated per hash and stored, with the parameters, in the hash string.
        self._argon2 = Argon2()

    def hash(self, password: str) -> str:
        return self._argon2.hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        """True if `password` matches. The comparison inside argon2 takes constant time."""
        try:
            return self._argon2.verify(password_hash, password)
        except VerifyMismatchError:
            return False
