"""
Tests for datetime utility functions.
"""

import pytest
from datetime import date, timedelta, timezone
from app.utils.datetime_utils import (
    calculate_booking_open_datetime,
    calculate_reminder_datetimes,
)


def test_booking_open_is_60_days_before_journey():
    """Booking should open exactly 60 days before journey at 08:00 IST."""
    journey = date(2026, 9, 1)  # arbitrary future date
    booking_open = calculate_booking_open_datetime(journey)

    # Convert back to IST to verify hour
    import pytz
    ist = pytz.timezone("Asia/Kolkata")
    ist_dt = booking_open.astimezone(ist)

    expected_booking_date = journey - timedelta(days=60)
    assert ist_dt.date() == expected_booking_date
    assert ist_dt.hour == 8
    assert ist_dt.minute == 0


def test_booking_open_is_utc_aware():
    journey = date(2026, 10, 15)
    booking_open = calculate_booking_open_datetime(journey)
    assert booking_open.tzinfo is not None
    assert booking_open.tzinfo == timezone.utc or str(booking_open.tzinfo) == "UTC"


def test_reminder_offsets_count():
    journey = date(2026, 10, 15)
    booking_open = calculate_booking_open_datetime(journey)
    reminders = calculate_reminder_datetimes(booking_open, [48, 24, 12])
    assert len(reminders) == 3


def test_reminder_offsets_labels():
    journey = date(2026, 10, 15)
    booking_open = calculate_booking_open_datetime(journey)
    reminders = calculate_reminder_datetimes(booking_open, [48, 24, 12])
    labels = {label for label, _ in reminders}
    assert labels == {"48h", "24h", "12h"}


def test_reminder_sorted_descending():
    journey = date(2026, 10, 15)
    booking_open = calculate_booking_open_datetime(journey)
    reminders = calculate_reminder_datetimes(booking_open, [48, 24, 12])
    times = [dt for _, dt in reminders]
    assert times == sorted(times, reverse=True)
