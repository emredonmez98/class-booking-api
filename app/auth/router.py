"""HTTP endpoints for accounts and sessions."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.dependencies import BearerTokenDep, CurrentUserDep, get_auth_service
from app.auth.repository import User
from app.auth.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.auth.service import AuthService, LoginResult

router = APIRouter(tags=["auth"])

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post("/auth/register", status_code=201, response_model=UserResponse)
def register(body: RegisterRequest, auth: AuthServiceDep) -> User:
    return auth.register(body.email, body.full_name, body.password.get_secret_value())


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, auth: AuthServiceDep) -> LoginResult:
    return auth.login(body.email, body.password.get_secret_value())


@router.post("/auth/logout", status_code=204)
def logout(token: BearerTokenDep, _user: CurrentUserDep, auth: AuthServiceDep) -> None:
    auth.logout(token)


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUserDep, auth: AuthServiceDep) -> User:
    return auth.get_user(user.id)
