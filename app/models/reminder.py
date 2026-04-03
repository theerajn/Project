"""
SQLAlchemy ORM models for booking reminders.
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class ReminderStatus(str, PyEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


class NotificationChannel(str, PyEnum):
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"


class BookingReminder(Base):
    """Stores a user's booking reminder request."""

    __tablename__ = "booking_reminders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)

    # Journey details
    journey_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    train_number: Mapped[str | None] = mapped_column(String(10), nullable=True)
    train_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    from_station: Mapped[str | None] = mapped_column(String(10), nullable=True)
    to_station: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # Calculated booking open time (60 days before journey at 08:00 IST)
    booking_open_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # State
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    reminder_logs: Mapped[list["ReminderLog"]] = relationship(
        "ReminderLog", back_populates="booking_reminder", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("email", "journey_date", name="uq_email_journey_date"),
    )

    def __repr__(self) -> str:
        return (
            f"<BookingReminder id={self.id} email={self.email} "
            f"journey_date={self.journey_date}>"
        )


class ReminderLog(Base):
    """Tracks each individual reminder notification sent (or attempted)."""

    __tablename__ = "reminder_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_reminder_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("booking_reminders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    channel: Mapped[NotificationChannel] = mapped_column(
        Enum(NotificationChannel), nullable=False
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[ReminderStatus] = mapped_column(
        Enum(ReminderStatus), default=ReminderStatus.PENDING, nullable=False, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Offset identifier for idempotency: e.g. "48h", "24h", "12h"
    offset_label: Mapped[str] = mapped_column(String(20), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    booking_reminder: Mapped["BookingReminder"] = relationship(
        "BookingReminder", back_populates="reminder_logs"
    )

    __table_args__ = (
        UniqueConstraint(
            "booking_reminder_id",
            "channel",
            "offset_label",
            name="uq_reminder_channel_offset",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ReminderLog id={self.id} status={self.status} "
            f"offset={self.offset_label} channel={self.channel}>"
        )
