"""FastAPI dependencies that protect endpoints.

An endpoint is protected by naming one of the *Dep types below as a parameter:
  CurrentUserDep  any logged-in user (401 otherwise)
  MemberDep       members only (403 for other roles)
  ...and so on. FastAPI runs the check before the endpoint body.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.repository import CurrentUser, Role
from app.auth.service import AuthService
from app.errors import ForbiddenError, UnauthorizedError

# auto_error=False: we raise our own 401 so it uses the API's error format.
_bearer_scheme = HTTPBearer(auto_error=False, description="Token from POST /auth/login")


def get_auth_service(request: Request) -> AuthService:
    service: AuthService = request.app.state.auth_service
    return service


def bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> str:
    """The token from the `Authorization: Bearer <token>` header."""
    if credentials is None:
        raise UnauthorizedError("UNAUTHENTICATED", "Missing bearer token")
    return credentials.credentials


def current_user(
    token: Annotated[str, Depends(bearer_token)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> CurrentUser:
    """Runs on every protected request: looks the token up and returns whose it is."""
    user = auth.authenticate(token)
    if user is None:
        raise UnauthorizedError("UNAUTHENTICATED", "Invalid or expired token")
    return user


def require_role(*allowed: Role) -> Callable[[CurrentUser], CurrentUser]:
    """Builds a dependency that allows only the given roles. Finer rules, such as
    "a coach may only see their own classes", are checked in the service layer."""

    def check_role(user: Annotated[CurrentUser, Depends(current_user)]) -> CurrentUser:
        if user.role not in allowed:
            raise ForbiddenError("FORBIDDEN", "Your role is not allowed to do this")
        return user

    return check_role


BearerTokenDep = Annotated[str, Depends(bearer_token)]
CurrentUserDep = Annotated[CurrentUser, Depends(current_user)]
MemberDep = Annotated[CurrentUser, Depends(require_role("member"))]
MemberOrAdminDep = Annotated[CurrentUser, Depends(require_role("member", "admin"))]
CoachOrAdminDep = Annotated[CurrentUser, Depends(require_role("coach", "admin"))]
