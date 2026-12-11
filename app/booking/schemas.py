"""Response bodies of the class and booking endpoints."""

from pydantic import BaseModel

from app.schemas import UtcDateTime


class ClassResponse(BaseModel):
    id: int
    title: str
    coach_name: str
    starts_at: UtcDateTime
    capacity: int
    spots_left: int


class BookingResponse(BaseModel):
    id: int
    class_id: int
    member_id: int
    created_at: UtcDateTime


class AttendeeResponse(BaseModel):
    booking_id: int
    member_name: str
    booked_at: UtcDateTime
