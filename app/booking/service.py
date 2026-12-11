"""Business rules for classes and bookings. This layer decides; the repositories only run SQL."""

import logging

from sqlalchemy import Engine

from app.auth.repository import CurrentUser
from app.booking.repository import (
    Attendee,
    Booking,
    BookingRepository,
    ClassRepository,
    ClassSummary,
    CreditRepository,
)
from app.errors import ConflictError, ForbiddenError, NotFoundError, PaymentRequiredError

logger = logging.getLogger(__name__)


class BookingService:
    def __init__(
        self,
        engine: Engine,
        classes: ClassRepository,
        bookings: BookingRepository,
        credits: CreditRepository,
    ) -> None:
        self._engine = engine
        self._classes = classes
        self._bookings = bookings
        self._credits = credits

    def list_upcoming_classes(self, limit: int) -> list[ClassSummary]:
        with self._engine.connect() as conn:
            return self._classes.list_upcoming(conn, limit)

    def book_class(self, member: CurrentUser, class_id: int) -> Booking:
        """Books one spot in a class and pays for it with one credit.

        All steps run in one transaction. `engine.begin()` commits when the block ends and
        rolls back if anything inside raises, so the member never pays for a spot they did
        not get, and never gets a spot they did not pay for.
        """
        with self._engine.begin() as conn:
            gym_class = self._classes.get_for_update(conn, class_id)  # row lock, see repository
            if gym_class is None:
                raise NotFoundError("CLASS_NOT_FOUND", "Class not found")
            if gym_class.has_started:
                raise ConflictError("CLASS_STARTED", "This class has already started")
            if self._bookings.exists(conn, class_id, member.id):
                raise ConflictError("ALREADY_BOOKED", "You have already booked this class")
            if self._bookings.count_for_class(conn, class_id) >= gym_class.capacity:
                raise ConflictError("CLASS_FULL", "This class is full")
            if not self._credits.try_debit(conn, member.id):
                raise PaymentRequiredError("INSUFFICIENT_CREDITS", "You have no credits left")
            booking = self._bookings.create(conn, class_id, member.id)

        logger.info(
            "Class booked",
            extra={"booking_id": booking.id, "class_id": class_id, "member_id": member.id},
        )
        return booking

    def cancel_booking(self, user: CurrentUser, booking_id: int) -> None:
        """Cancels a booking and refunds its credit. Members may cancel their own bookings,
        admins any booking. Nothing is refunded once the class has started."""
        with self._engine.begin() as conn:
            booking = self._bookings.get_for_cancel(conn, booking_id)
            # Someone else's booking is reported as "not found" rather than "forbidden",
            # so members cannot find out which booking ids exist.
            if booking is None or (booking.member_id != user.id and user.role != "admin"):
                raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found")
            if booking.class_has_started:
                raise ConflictError("CLASS_STARTED", "A started class cannot be cancelled")
            # If two requests cancel the same booking at once, only one delete succeeds,
            # so the credit is refunded once.
            if not self._bookings.delete(conn, booking_id):
                raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found")
            self._credits.refund(conn, booking.member_id)

        logger.info("Booking cancelled", extra={"booking_id": booking_id, "user_id": user.id})

    def list_attendees(self, user: CurrentUser, class_id: int) -> list[Attendee]:
        """Who booked a class. Coaches may see their own classes only, admins every class."""
        with self._engine.connect() as conn:
            gym_class = self._classes.get(conn, class_id)
            if gym_class is None:
                raise NotFoundError("CLASS_NOT_FOUND", "Class not found")
            is_own_class = user.role == "coach" and gym_class.coach_id == user.id
            if not (user.role == "admin" or is_own_class):
                raise ForbiddenError("NOT_YOUR_CLASS", "You can only see your own classes")
            return self._bookings.list_attendees(conn, class_id)
