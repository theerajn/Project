"""
Service layer — all business logic lives here.
Services orchestrate repositories, utilities and notifications.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.logger import setup_logger
from app.models.reminder import BookingReminder, NotificationChannel, ReminderLog
from app.notifications.notifiers import build_reminder_message, get_notifier
from app.repositories.reminder_repository import (
    BookingReminderRepository,
    ReminderLogRepository,
)
from app.schemas.reminder import BookingReminderCreate
from app.utils.datetime_utils import (
    calculate_booking_open_datetime,
    calculate_reminder_datetimes,
    utc_now,
)

settings = get_settings()
logger = setup_logger("services")


class ReminderService:
    """Orchestrates reminder creation and dispatching."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.reminder_repo = BookingReminderRepository(session)
        self.log_repo = ReminderLogRepository(session)

    # ── Create ────────────────────────────────────────────────────────────────

    async def create_reminder(
        self, payload: BookingReminderCreate
    ) -> BookingReminder:
        """
        Idempotent: if an active reminder already exists for the same
        email + journey_date, return the existing one.
        """
        # Idempotency check
        if payload.email:
            booking_open_at = calculate_booking_open_datetime(payload.journey_date)
            journey_dt = datetime(
                payload.journey_date.year,
                payload.journey_date.month,
                payload.journey_date.day,
                tzinfo=timezone.utc,
            )
            existing = await self.reminder_repo.get_by_email_and_journey(
                payload.email, journey_dt
            )
            if existing:
                logger.info(
                    "Duplicate reminder request — returning existing id=%s", existing.id
                )
                return existing

        booking_open_at = calculate_booking_open_datetime(payload.journey_date)
        journey_dt = datetime(
            payload.journey_date.year,
            payload.journey_date.month,
            payload.journey_date.day,
            tzinfo=timezone.utc,
        )

        reminder = BookingReminder(
            email=payload.email,
            phone=payload.phone,
            journey_date=journey_dt,
            booking_open_at=booking_open_at,
            train_number=payload.train_number,
            train_name=payload.train_name,
            from_station=payload.from_station,
            to_station=payload.to_station,
        )
        reminder = await self.reminder_repo.create(reminder)

        # Schedule reminder logs
        await self._schedule_reminder_logs(reminder)

        logger.info(
            "Created reminder id=%s for email=%s journey=%s booking_opens=%s",
            reminder.id,
            reminder.email,
            payload.journey_date,
            booking_open_at,
        )
        # Fetch fresh with relationships loaded to avoid MissingGreenlet on lazy load
        refreshed_reminder = await self.reminder_repo.get_by_id(reminder.id)
        if refreshed_reminder:
            return refreshed_reminder
        return reminder

    # ── Schedule logs (idempotent) ────────────────────────────────────────────

    async def _schedule_reminder_logs(self, reminder: BookingReminder) -> None:
        """Create ReminderLog rows for each offset × channel (idempotent)."""
        offsets = settings.REMINDER_OFFSETS_HOURS
        reminders = calculate_reminder_datetimes(reminder.booking_open_at, offsets)

        channels = [NotificationChannel.EMAIL] if reminder.email else []
        if reminder.phone:
            channels.append(NotificationChannel.SMS)

        for offset_label, scheduled_at in reminders:
            for channel in channels:
                already_exists = await self.log_repo.exists(
                    reminder.id, channel.value, offset_label
                )
                if already_exists:
                    logger.debug(
                        "Log already exists: reminder=%s channel=%s offset=%s",
                        reminder.id, channel.value, offset_label,
                    )
                    continue

                log = ReminderLog(
                    booking_reminder_id=reminder.id,
                    channel=channel,
                    scheduled_at=scheduled_at,
                    offset_label=offset_label,
                )
                await self.log_repo.create(log)
                logger.debug(
                    "Scheduled log: reminder=%s channel=%s offset=%s at=%s",
                    reminder.id, channel.value, offset_label, scheduled_at,
                )

    # ── Get ───────────────────────────────────────────────────────────────────

    async def get_reminder(self, reminder_id: uuid.UUID) -> BookingReminder | None:
        return await self.reminder_repo.get_by_id(reminder_id)

    # ── Cancel ────────────────────────────────────────────────────────────────

    async def cancel_reminder(self, reminder_id: uuid.UUID) -> bool:
        return await self.reminder_repo.deactivate(reminder_id)

    # ── Dispatch pending ──────────────────────────────────────────────────────

    async def dispatch_pending_reminders(self) -> dict[str, int]:
        """
        Called by the APScheduler job.
        Fetches all pending ReminderLogs whose scheduled_at <= now,
        sends the notification, and updates status.
        """
        now = utc_now()
        pending_logs = await self.log_repo.get_pending_logs(before=now)

        sent, failed = 0, 0

        for log in pending_logs:
            r = log.booking_reminder
            if not r or not r.is_active:
                continue

            subject, plain, html = build_reminder_message(
                offset_label=log.offset_label,
                booking_open_at=r.booking_open_at,
                train_number=r.train_number,
                train_name=r.train_name,
                from_station=r.from_station,
                to_station=r.to_station,
                journey_date=r.journey_date,
            )

            recipient = r.email if log.channel.value == "email" else r.phone
            if not recipient:
                logger.warning("No recipient for log id=%s, skipping", log.id)
                continue

            notifier = get_notifier(log.channel.value)
            success = await notifier.send(
                recipient=recipient,
                subject=subject,
                body_text=plain,
                body_html=html,
            )

            if success:
                await self.log_repo.mark_sent(log.id, utc_now())
                sent += 1
            else:
                await self.log_repo.mark_failed(log.id, "Notification send failed")
                failed += 1

        logger.info("Dispatch complete: sent=%d failed=%d", sent, failed)
        return {"sent": sent, "failed": failed}
