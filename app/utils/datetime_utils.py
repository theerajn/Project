"""
Pure utility functions — no I/O, no side effects.
"""

from datetime import date, datetime, timedelta, timezone

import pytz

IST = pytz.timezone("Asia/Kolkata")

BOOKING_OPEN_DAYS_BEFORE = 60  # 60 days before journey
BOOKING_OPEN_HOUR = 8           # 08:00 AM IST
BOOKING_OPEN_MINUTE = 0


def calculate_booking_open_datetime(journey_date: date) -> datetime:
    """
    Return the exact UTC-aware datetime when IRCTC booking opens.

    Booking opens 60 days before the journey date at 08:00 AM IST.
    The journey_date itself is NOT included in the 60-day count.

    Args:
        journey_date: The traveller's journey date.

    Returns:
        UTC-aware datetime of booking open window.
    """
    booking_date = journey_date - timedelta(days=BOOKING_OPEN_DAYS_BEFORE)
    naive_booking_open = datetime(
        booking_date.year,
        booking_date.month,
        booking_date.day,
        BOOKING_OPEN_HOUR,
        BOOKING_OPEN_MINUTE,
        0,
    )
    ist_booking_open = IST.localize(naive_booking_open)
    return ist_booking_open.astimezone(timezone.utc)


def calculate_reminder_datetimes(
    booking_open_at: datetime,
    offsets_hours: list[int] | None = None,
) -> list[tuple[str, datetime]]:
    """
    Compute reminder datetimes based on offsets before booking opens.

    Args:
        booking_open_at:  UTC-aware booking open datetime.
        offsets_hours:    List of hours-before-open to remind (default [48, 24, 12]).

    Returns:
        List of (label, utc_datetime) tuples, sorted descending by time.
    """
    if offsets_hours is None:
        offsets_hours = [48, 24, 12]

    reminders: list[tuple[str, datetime]] = []
    for hours in offsets_hours:
        label = f"{hours}h"
        reminder_dt = booking_open_at - timedelta(hours=hours)
        reminders.append((label, reminder_dt))

    return sorted(reminders, key=lambda x: x[1], reverse=True)


def utc_now() -> datetime:
    """Return timezone-aware UTC now."""
    return datetime.now(tz=timezone.utc)


def to_ist(dt: datetime) -> datetime:
    """Convert any tz-aware datetime to IST."""
    return dt.astimezone(IST)


def format_ist(dt: datetime, fmt: str = "%d %b %Y, %I:%M %p IST") -> str:
    """Return human-readable IST string."""
    return to_ist(dt).strftime(fmt)
