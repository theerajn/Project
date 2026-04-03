"""
APScheduler setup — runs the reminder dispatch job on a schedule.
"""

import asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.logger import setup_logger
from app.services.reminder_service import ReminderService

settings = get_settings()
logger = setup_logger("scheduler")

scheduler = AsyncIOScheduler(timezone=settings.SCHEDULER_TIMEZONE)


async def _dispatch_reminders_job() -> None:
    """Job entrypoint — creates its own DB session per execution."""
    logger.info("Scheduler job triggered: dispatching pending reminders")
    async with AsyncSessionLocal() as session:
        try:
            service = ReminderService(session)
            result = await service.dispatch_pending_reminders()
            await session.commit()
            logger.info("Scheduler job done: %s", result)
        except Exception as exc:
            await session.rollback()
            logger.error("Scheduler job failed: %s", exc, exc_info=True)


def start_scheduler() -> None:
    """Add jobs and start the scheduler."""
    # Poll every 5 minutes; APScheduler is idempotent per run
    scheduler.add_job(
        _dispatch_reminders_job,
        trigger=IntervalTrigger(minutes=5),
        id="dispatch_reminders",
        name="Dispatch Pending Reminders",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=120,
    )
    scheduler.start()
    logger.info("APScheduler started — polling every 5 minutes")


def stop_scheduler() -> None:
    """Gracefully stop the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped")
