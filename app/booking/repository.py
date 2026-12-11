"""SQL for classes, bookings and credit balances.

Values are always passed as bound parameters (:name) and never formatted into the SQL string.
Time checks use the database clock (UTC_TIMESTAMP), so there is one source of "now".
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Connection, RowMapping, text


@dataclass(frozen=True)
class GymClass:
    id: int
    title: str
    coach_id: int
    starts_at: datetime
    capacity: int
    has_started: bool


@dataclass(frozen=True)
class ClassSummary:
    id: int
    title: str
    coach_name: str
    starts_at: datetime
    capacity: int
    spots_left: int


@dataclass(frozen=True)
class Booking:
    id: int
    class_id: int
    member_id: int
    created_at: datetime


@dataclass(frozen=True)
class BookingToCancel:
    id: int
    member_id: int
    class_has_started: bool


@dataclass(frozen=True)
class Attendee:
    booking_id: int
    member_name: str
    booked_at: datetime


def _to_gym_class(row: RowMapping) -> GymClass:
    return GymClass(
        id=row["id"],
        title=row["title"],
        coach_id=row["coach_id"],
        starts_at=row["starts_at"],
        capacity=row["capacity"],
        has_started=bool(row["has_started"]),
    )


class ClassRepository:
    def list_upcoming(self, conn: Connection, limit: int) -> list[ClassSummary]:
        rows = conn.execute(
            text(
                """
                SELECT c.id, c.title, u.full_name AS coach_name, c.starts_at, c.capacity,
                       c.capacity - COUNT(b.id) AS spots_left
                  FROM gym_classes c
                  JOIN users u ON u.id = c.coach_id
                  LEFT JOIN bookings b ON b.class_id = c.id
                 WHERE c.starts_at > UTC_TIMESTAMP(6)
                 GROUP BY c.id, c.title, u.full_name, c.starts_at, c.capacity
                 ORDER BY c.starts_at
                 LIMIT :limit
                """
            ),
            {"limit": limit},
        ).mappings()
        return [ClassSummary(**row) for row in rows]

    def get(self, conn: Connection, class_id: int) -> GymClass | None:
        row = (
            conn.execute(
                text(
                    """
                    SELECT id, title, coach_id, starts_at, capacity,
                           starts_at <= UTC_TIMESTAMP(6) AS has_started
                      FROM gym_classes
                     WHERE id = :class_id
                    """
                ),
                {"class_id": class_id},
            )
            .mappings()
            .first()
        )
        return _to_gym_class(row) if row else None

    def get_for_update(self, conn: Connection, class_id: int) -> GymClass | None:
        """Like get(), but also locks the class row until the transaction ends. Other bookings
        for the same class wait at this line, so they check capacity one at a time."""
        row = (
            conn.execute(
                text(
                    """
                    SELECT id, title, coach_id, starts_at, capacity,
                           starts_at <= UTC_TIMESTAMP(6) AS has_started
                      FROM gym_classes
                     WHERE id = :class_id
                       FOR UPDATE
                    """
                ),
                {"class_id": class_id},
            )
            .mappings()
            .first()
        )
        return _to_gym_class(row) if row else None


class BookingRepository:
    def exists(self, conn: Connection, class_id: int, member_id: int) -> bool:
        row = conn.execute(
            text("SELECT 1 FROM bookings WHERE class_id = :class_id AND member_id = :member_id"),
            {"class_id": class_id, "member_id": member_id},
        ).first()
        return row is not None

    def count_for_class(self, conn: Connection, class_id: int) -> int:
        count: int = conn.execute(
            text("SELECT COUNT(*) FROM bookings WHERE class_id = :class_id"),
            {"class_id": class_id},
        ).scalar_one()
        return count

    def create(self, conn: Connection, class_id: int, member_id: int) -> Booking:
        row = (
            conn.execute(
                text(
                    "INSERT INTO bookings (class_id, member_id) VALUES (:class_id, :member_id)"
                    " RETURNING id, class_id, member_id, created_at"
                ),
                {"class_id": class_id, "member_id": member_id},
            )
            .mappings()
            .one()
        )
        return Booking(**row)

    def get_for_cancel(self, conn: Connection, booking_id: int) -> BookingToCancel | None:
        row = (
            conn.execute(
                text(
                    """
                    SELECT b.id, b.member_id, c.starts_at <= UTC_TIMESTAMP(6) AS class_has_started
                      FROM bookings b
                      JOIN gym_classes c ON c.id = b.class_id
                     WHERE b.id = :booking_id
                    """
                ),
                {"booking_id": booking_id},
            )
            .mappings()
            .first()
        )
        if row is None:
            return None
        return BookingToCancel(
            id=row["id"],
            member_id=row["member_id"],
            class_has_started=bool(row["class_has_started"]),
        )

    def delete(self, conn: Connection, booking_id: int) -> bool:
        """Deletes the booking. False if it was already gone, e.g. cancelled by a request
        that ran a moment earlier."""
        result = conn.execute(
            text("DELETE FROM bookings WHERE id = :booking_id"), {"booking_id": booking_id}
        )
        return result.rowcount == 1

    def list_attendees(self, conn: Connection, class_id: int) -> list[Attendee]:
        # Names only: a coach does not need members' emails to run a class.
        rows = conn.execute(
            text(
                """
                SELECT b.id AS booking_id, u.full_name AS member_name, b.created_at AS booked_at
                  FROM bookings b
                  JOIN users u ON u.id = b.member_id
                 WHERE b.class_id = :class_id
                 ORDER BY b.created_at
                """
            ),
            {"class_id": class_id},
        ).mappings()
        return [Attendee(**row) for row in rows]


class CreditRepository:
    """Members' credit balances, kept on the users table. A production billing system would
    use an append-only ledger instead (see README)."""

    def try_debit(self, conn: Connection, member_id: int) -> bool:
        """Takes one credit if the member has one left. The check and the update are a single
        statement, so two bookings cannot both spend the member's last credit."""
        result = conn.execute(
            text(
                "UPDATE users SET credit_balance = credit_balance - 1"
                " WHERE id = :member_id AND credit_balance > 0"
            ),
            {"member_id": member_id},
        )
        return result.rowcount == 1

    def refund(self, conn: Connection, member_id: int) -> None:
        conn.execute(
            text("UPDATE users SET credit_balance = credit_balance + 1 WHERE id = :member_id"),
            {"member_id": member_id},
        )
