"""
API routers for booking reminders.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.logger import setup_logger
from app.schemas.reminder import APIResponse, BookingReminderCreate, BookingReminderResponse
from app.services.reminder_service import ReminderService

logger = setup_logger("api.reminders")

router = APIRouter(prefix="/reminders", tags=["Booking Reminders"])


@router.post(
    "/",
    response_model=APIResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a booking reminder",
    description=(
        "Register a new IRCTC ticket booking reminder. "
        "Reminders are sent at 48h, 24h and 12h before the booking window opens."
    ),
)
async def create_reminder(
    payload: BookingReminderCreate,
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    service = ReminderService(db)
    reminder = await service.create_reminder(payload)
    response_data = BookingReminderResponse.model_validate(reminder)
    return APIResponse(
        success=True,
        message="Booking reminder created successfully.",
        data=response_data,
    )

@router.get(
    "/",
    response_model=APIResponse,
    summary="List all reminders",
)
async def list_reminders(
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    service = ReminderService(db)
    reminders = await service.reminder_repo.list_active()
    return APIResponse(
        success=True,
        message="Reminders fetched successfully.",
        data={"items": [BookingReminderResponse.model_validate(r) for r in reminders]},
    )


@router.get(
    "/{reminder_id}",
    response_model=APIResponse,
    summary="Get a reminder by ID",
)
async def get_reminder(
    reminder_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    service = ReminderService(db)
    reminder = await service.get_reminder(reminder_id)
    if not reminder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reminder {reminder_id} not found.",
        )
    return APIResponse(
        success=True,
        message="Reminder fetched successfully.",
        data=BookingReminderResponse.model_validate(reminder),
    )


@router.delete(
    "/{reminder_id}",
    response_model=APIResponse,
    summary="Cancel a reminder",
)
async def cancel_reminder(
    reminder_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    service = ReminderService(db)
    cancelled = await service.cancel_reminder(reminder_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reminder {reminder_id} not found.",
        )
    return APIResponse(
        success=True,
        message="Reminder cancelled successfully.",
    )
