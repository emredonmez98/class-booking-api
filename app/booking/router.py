"""HTTP endpoints for classes and bookings."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.auth.dependencies import CoachOrAdminDep, CurrentUserDep, MemberDep, MemberOrAdminDep
from app.booking.repository import Attendee, Booking, ClassSummary
from app.booking.schemas import AttendeeResponse, BookingResponse, ClassResponse
from app.booking.service import BookingService

router = APIRouter(tags=["classes and bookings"])

# Ids are INT columns. Anything outside this range cannot exist, so it is rejected (422)
# before it reaches the database.
DatabaseId = Annotated[int, Path(ge=1, le=2_147_483_647)]


def get_booking_service(request: Request) -> BookingService:
    service: BookingService = request.app.state.booking_service
    return service


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]


@router.get("/classes", response_model=list[ClassResponse])
def list_classes(
    _user: CurrentUserDep,
    service: BookingServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[ClassSummary]:
    return service.list_upcoming_classes(limit)


@router.post("/classes/{class_id}/bookings", status_code=201, response_model=BookingResponse)
def book_class(class_id: DatabaseId, member: MemberDep, service: BookingServiceDep) -> Booking:
    """A member books a spot in a class and pays one credit. This is the request the README
    follows from start to finish.

    Before this body runs, FastAPI has already validated `class_id` (422 if invalid) and
    resolved `member` from the bearer token (401 if missing or expired, 403 if not a member).
    The returned Booking is serialized through BookingResponse, which only lists safe fields.
    """
    return service.book_class(member, class_id)


@router.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(
    booking_id: DatabaseId, user: MemberOrAdminDep, service: BookingServiceDep
) -> None:
    service.cancel_booking(user, booking_id)


@router.get("/classes/{class_id}/bookings", response_model=list[AttendeeResponse])
def list_attendees(
    class_id: DatabaseId, user: CoachOrAdminDep, service: BookingServiceDep
) -> list[Attendee]:
    return service.list_attendees(user, class_id)
