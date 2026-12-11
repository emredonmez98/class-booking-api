"""Request and response bodies of the auth endpoints."""

from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
)

from app.auth.repository import Role
from app.schemas import UtcDateTime

Email = Annotated[EmailStr, AfterValidator(str.lower)]


class RegisterRequest(BaseModel):
    # A request that sends e.g. "role": "admin" is rejected, not silently ignored.
    model_config = ConfigDict(extra="forbid")

    email: Email
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    # SecretStr: masked if this object is ever printed or logged. The upper limit stops
    # huge inputs from being fed to the (deliberately expensive) hash function.
    password: SecretStr = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: SecretStr = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """What the API reveals about a user. An allowlist: the password hash, or any column
    added later, is never returned by accident."""

    id: int
    email: str
    full_name: str
    role: Role
    credit_balance: int


class LoginResponse(BaseModel):
    token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105 (a token type, not a secret)
    expires_at: UtcDateTime
    user: UserResponse
