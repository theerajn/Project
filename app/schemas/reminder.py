"""
Pydantic schemas for request / response validation.
"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class BookingReminderCreate(BaseModel):
    """Payload to create a new booking reminder."""

    email: EmailStr | None = Field(
        default=None,
        description="User email address for notifications",
        examples=["user@example.com"],
    )
    phone: str | None = Field(
        default=None,
        description="Phone number in E.164 format (+91XXXXXXXXXX)",
        examples=["+919876543210"],
        pattern=r"^\+?[1-9]\d{7,14}$",
    )
    journey_date: date = Field(
        description="Date of journey (YYYY-MM-DD). Must be at least 61 days in the future.",
        examples=["2026-07-15"],
    )
    train_number: str | None = Field(default=None, max_length=10, examples=["12302"])
    train_name: str | None = Field(default=None, max_length=100, examples=["Rajdhani Express"])
    from_station: str | None = Field(default=None, max_length=10, examples=["NDLS"])
    to_station: str | None = Field(default=None, max_length=10, examples=["HWH"])

    @model_validator(mode="after")
    def validate_contact(self) -> "BookingReminderCreate":
        if not self.email and not self.phone:
            raise ValueError("At least one of 'email' or 'phone' must be provided.")
        return self

    @field_validator("journey_date")
    @classmethod
    def validate_journey_date(cls, v: date) -> date:
        from datetime import date as date_cls
        today = date_cls.today()
        # Booking opens 60 days before journey; booking must still be in the future
        if (v - today).days < 61:
            raise ValueError(
                "Journey date must be at least 61 days from today so booking is still open."
            )
        return v

    model_config = {"json_schema_extra": {"example": {
        "email": "john.doe@example.com",
        "journey_date": "2026-08-01",
        "train_number": "12302",
        "train_name": "Rajdhani Express",
        "from_station": "NDLS",
        "to_station": "HWH",
    }}}


class ReminderLogResponse(BaseModel):
    id: int
    channel: str
    scheduled_at: datetime
    sent_at: datetime | None
    status: str
    offset_label: str

    model_config = {"from_attributes": True}


class BookingReminderResponse(BaseModel):
    id: uuid.UUID
    email: str | None
    phone: str | None
    journey_date: datetime
    booking_open_at: datetime
    train_number: str | None
    train_name: str | None
    from_station: str | None
    to_station: str | None
    is_active: bool
    created_at: datetime
    reminder_logs: list[ReminderLogResponse] = []

    model_config = {"from_attributes": True}


from typing import Any 

class APIResponse(BaseModel):
    """Generic API success envelope."""
    success: bool = True
    message: str
    data: Any = None
