"""Registration, login, logout and session checks."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.conftest import PASSWORD, Account

NEW_PASSWORD = "a-long-enough-password"


def register(client: TestClient, **overrides: str) -> dict[str, object]:
    body = {"email": "Jane@Example.com", "full_name": "Jane Doe", "password": NEW_PASSWORD}
    response = client.post("/auth/register", json=body | overrides)
    return {"status": response.status_code, "body": response.json(), "text": response.text}


def test_register_stores_an_argon2_hash_and_never_returns_it(
    client: TestClient, engine: Engine
) -> None:
    result = register(client)

    assert result["status"] == 201
    assert result["body"] == {
        "id": result["body"]["id"],  # type: ignore[index]
        "email": "jane@example.com",
        "full_name": "Jane Doe",
        "role": "member",
        "credit_balance": 0,
    }
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT password_hash FROM users")).scalar_one()
    assert stored.startswith("$argon2id$")
    assert NEW_PASSWORD not in stored


def test_register_cannot_choose_a_role(client: TestClient) -> None:
    result = register(client, role="admin")

    assert result["status"] == 422


def test_register_rejects_a_taken_email_in_any_case(client: TestClient) -> None:
    register(client)
    result = register(client, email="JANE@example.com")

    assert result["status"] == 409
    assert result["body"]["error"]["code"] == "EMAIL_TAKEN"  # type: ignore[index]


def test_validation_errors_do_not_echo_the_password(client: TestClient) -> None:
    result = register(client, password="short-pw")

    assert result["status"] == 422
    assert result["body"]["error"]["fields"][0]["field"] == "password"  # type: ignore[index]
    assert "short-pw" not in str(result["text"])


def test_login_returns_a_token_that_identifies_the_user(client: TestClient) -> None:
    register(client)

    login = client.post("/auth/login", json={"email": "jane@example.com", "password": NEW_PASSWORD})
    token = login.json()["token"]
    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert login.status_code == 200
    assert login.json()["expires_at"].endswith("Z")
    assert me.status_code == 200
    assert me.json()["email"] == "jane@example.com"


def test_wrong_password_and_unknown_email_look_the_same(
    client: TestClient, make_account: Callable[..., Account]
) -> None:
    account = make_account()

    wrong_password = client.post(
        "/auth/login", json={"email": account.email, "password": "not-the-password"}
    )
    unknown_email = client.post(
        "/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_logout_revokes_the_token(client: TestClient, make_account: Callable[..., Account]) -> None:
    account = make_account()

    logout = client.post("/auth/logout", headers=account.headers)
    after = client.get("/me", headers=account.headers)

    assert logout.status_code == 204
    assert after.status_code == 401


def test_expired_sessions_are_rejected(
    client: TestClient, make_account: Callable[..., Account], engine: Engine
) -> None:
    account = make_account()
    with engine.begin() as conn:
        conn.execute(text("UPDATE sessions SET expires_at = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND"))

    assert client.get("/me", headers=account.headers).status_code == 401
