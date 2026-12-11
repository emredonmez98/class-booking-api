"""POST /classes/{id}/bookings and the endpoints around it."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from tests.conftest import Account

MakeAccount = Callable[..., Account]
MakeClass = Callable[..., int]
Counter = Callable[[int], int]


def book(client: TestClient, account: Account, class_id: int) -> tuple[int, dict[str, object]]:
    response = client.post(f"/classes/{class_id}/bookings", headers=account.headers)
    return response.status_code, response.json()


def error_code(body: dict[str, object]) -> object:
    error = body["error"]
    assert isinstance(error, dict)
    return error["code"]


def test_member_books_a_spot_and_pays_one_credit(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    credits_of: Counter,
) -> None:
    member = make_account(credits=3)
    class_id = make_class(coach.id)

    status, body = book(client, member, class_id)

    assert status == 201
    assert body["class_id"] == class_id
    assert body["member_id"] == member.id
    assert str(body["created_at"]).endswith("Z")
    assert credits_of(member.id) == 2


def test_booking_needs_a_valid_token(
    client: TestClient, make_class: MakeClass, coach: Account
) -> None:
    class_id = make_class(coach.id)

    missing = client.post(f"/classes/{class_id}/bookings")
    invalid = client.post(
        f"/classes/{class_id}/bookings", headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert error_code(invalid.json()) == "UNAUTHENTICATED"


def test_only_members_can_book(client: TestClient, make_class: MakeClass, coach: Account) -> None:
    status, body = book(client, coach, make_class(coach.id))

    assert status == 403
    assert error_code(body) == "FORBIDDEN"


def test_unknown_class_is_404(client: TestClient, make_account: MakeAccount) -> None:
    status, body = book(client, make_account(), 999_999)

    assert status == 404
    assert error_code(body) == "CLASS_NOT_FOUND"


def test_invalid_class_id_is_rejected_before_the_database(
    client: TestClient, make_account: MakeAccount
) -> None:
    member = make_account()

    for bad_id in ("abc", "0", "99999999999"):
        response = client.post(f"/classes/{bad_id}/bookings", headers=member.headers)
        assert response.status_code == 422
        assert error_code(response.json()) == "VALIDATION_FAILED"


def test_booking_twice_is_rejected_and_charged_once(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    credits_of: Counter,
) -> None:
    member = make_account(credits=5)
    class_id = make_class(coach.id)

    book(client, member, class_id)
    status, body = book(client, member, class_id)

    assert status == 409
    assert error_code(body) == "ALREADY_BOOKED"
    assert credits_of(member.id) == 4


def test_full_class_is_rejected_without_charging(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    credits_of: Counter,
) -> None:
    class_id = make_class(coach.id, capacity=1)
    book(client, make_account(), class_id)
    late_member = make_account(credits=5)

    status, body = book(client, late_member, class_id)

    assert status == 409
    assert error_code(body) == "CLASS_FULL"
    assert credits_of(late_member.id) == 5


def test_started_class_cannot_be_booked(
    client: TestClient, make_account: MakeAccount, make_class: MakeClass, coach: Account
) -> None:
    class_id = make_class(coach.id, starts_in_hours=-1)

    status, body = book(client, make_account(), class_id)

    assert status == 409
    assert error_code(body) == "CLASS_STARTED"


def test_member_without_credits_gets_402_and_no_booking(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    bookings_of: Counter,
) -> None:
    class_id = make_class(coach.id)

    status, body = book(client, make_account(credits=0), class_id)

    assert status == 402
    assert error_code(body) == "INSUFFICIENT_CREDITS"
    assert bookings_of(class_id) == 0


def test_concurrent_bookings_never_overbook(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    bookings_of: Counter,
) -> None:
    """Ten members race for three spots. The row lock lets exactly three through."""
    class_id = make_class(coach.id, capacity=3)
    members = [make_account() for _ in range(10)]

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda m: book(client, m, class_id), members))

    statuses = sorted(status for status, _ in results)
    assert statuses == [201] * 3 + [409] * 7
    assert bookings_of(class_id) == 3


def test_concurrent_bookings_cannot_spend_the_same_credit_twice(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    credits_of: Counter,
) -> None:
    """One credit, two different classes booked at the same moment: only one booking wins."""
    member = make_account(credits=1)
    class_ids = [make_class(coach.id), make_class(coach.id)]

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda class_id: book(client, member, class_id), class_ids))

    assert sorted(status for status, _ in results) == [201, 402]
    assert credits_of(member.id) == 0


def test_cancelling_refunds_the_credit(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    credits_of: Counter,
) -> None:
    member = make_account(credits=1)
    _, booking = book(client, member, make_class(coach.id))

    response = client.delete(f"/bookings/{booking['id']}", headers=member.headers)
    again = client.delete(f"/bookings/{booking['id']}", headers=member.headers)

    assert response.status_code == 204
    assert again.status_code == 404
    assert credits_of(member.id) == 1


def test_members_cannot_cancel_other_members_bookings(
    client: TestClient,
    make_account: MakeAccount,
    make_class: MakeClass,
    coach: Account,
    bookings_of: Counter,
) -> None:
    owner, other = make_account(), make_account()
    class_id = make_class(coach.id)
    _, booking = book(client, owner, class_id)

    response = client.delete(f"/bookings/{booking['id']}", headers=other.headers)

    assert response.status_code == 404  # not 403: do not confirm the booking exists
    assert bookings_of(class_id) == 1


def test_only_the_classes_coach_or_an_admin_sees_attendees(
    client: TestClient, make_account: MakeAccount, make_class: MakeClass, coach: Account
) -> None:
    class_id = make_class(coach.id)
    member = make_account()
    book(client, member, class_id)
    other_coach = make_account(role="coach")
    admin = make_account(role="admin")

    def attendees(account: Account) -> int:
        return client.get(f"/classes/{class_id}/bookings", headers=account.headers).status_code

    assert attendees(coach) == 200
    assert attendees(admin) == 200
    assert attendees(other_coach) == 403
    assert attendees(member) == 403
    names = client.get(f"/classes/{class_id}/bookings", headers=coach.headers).json()
    assert names == [
        {
            "booking_id": names[0]["booking_id"],
            "member_name": member.email,
            "booked_at": names[0]["booked_at"],
        }
    ]


def test_class_list_shows_spots_left(
    client: TestClient, make_account: MakeAccount, make_class: MakeClass, coach: Account
) -> None:
    class_id = make_class(coach.id, capacity=4)
    make_class(coach.id, starts_in_hours=-2)  # already started: not listed
    member = make_account()
    book(client, member, class_id)

    classes = client.get("/classes", headers=member.headers).json()

    assert [(c["id"], c["spots_left"]) for c in classes] == [(class_id, 3)]
