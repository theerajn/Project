"""
Repository (Data Access Layer) for booking reminders.
All database queries are isolated here — services never touch the ORM directly.
"""

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.reminder import BookingReminder, ReminderLog, ReminderStatus
from app.logger import setup_logger

logger = setup_logger("repository")


class BookingReminderRepository:
    """CRUD + query operations for BookingReminder."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, reminder: BookingReminder) -> BookingReminder:
        self.session.add(reminder)
        await self.session.flush()
        await self.session.refresh(reminder)
        return reminder

    async def get_by_id(self, reminder_id: uuid.UUID) -> BookingReminder | None:
        result = await self.session.execute(
            select(BookingReminder)
            .where(BookingReminder.id == reminder_id)
            .options(selectinload(BookingReminder.reminder_logs))
        )
        return result.scalar_one_or_none()

    async def get_by_email_and_journey(
        self, email: str, journey_date: datetime
    ) -> BookingReminder | None:
        """Used for idempotency — detect duplicate registrations."""
        result = await self.session.execute(
            select(BookingReminder)
            .where(
                BookingReminder.email == email,
                BookingReminder.journey_date == journey_date,
                BookingReminder.is_active.is_(True),
            )
            .options(selectinload(BookingReminder.reminder_logs))
        )
        return result.scalar_one_or_none()

    async def list_active(self) -> list[BookingReminder]:
        result = await self.session.execute(
            select(BookingReminder)
            .where(BookingReminder.is_active.is_(True))
            .options(selectinload(BookingReminder.reminder_logs))
        )
        return list(result.scalars().all())

    async def deactivate(self, reminder_id: uuid.UUID) -> bool:
        result = await self.session.execute(
            update(BookingReminder)
            .where(BookingReminder.id == reminder_id)
            .values(is_active=False)
        )
        return result.rowcount > 0  # type: ignore[return-value]


class ReminderLogRepository:
    """CRUD operations for ReminderLog."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, log: ReminderLog) -> ReminderLog:
        self.session.add(log)
        await self.session.flush()
        return log

    async def get_pending_logs(self, before: datetime) -> list[ReminderLog]:
        """Fetch all pending logs whose scheduled_at <= before."""
        result = await self.session.execute(
            select(ReminderLog)
            .where(
                ReminderLog.status == ReminderStatus.PENDING,
                ReminderLog.scheduled_at <= before,
            )
            .options(selectinload(ReminderLog.booking_reminder))
        )
        return list(result.scalars().all())

    async def mark_sent(self, log_id: int, sent_at: datetime) -> None:
        await self.session.execute(
            update(ReminderLog)
            .where(ReminderLog.id == log_id)
            .values(status=ReminderStatus.SENT, sent_at=sent_at)
        )

    async def mark_failed(self, log_id: int, error: str) -> None:
        await self.session.execute(
            update(ReminderLog)
            .where(ReminderLog.id == log_id)
            .values(status=ReminderStatus.FAILED, error_message=error[:1000])
        )

    async def exists(
        self,
        booking_reminder_id: uuid.UUID,
        channel: str,
        offset_label: str,
    ) -> bool:
        """Check whether a log already exists (idempotency guard)."""
        result = await self.session.execute(
            select(ReminderLog.id).where(
                ReminderLog.booking_reminder_id == booking_reminder_id,
                ReminderLog.channel == channel,
                ReminderLog.offset_label == offset_label,
            )
        )
        return result.scalar_one_or_none() is not None
