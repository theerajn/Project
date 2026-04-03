"""
Health-check endpoint.
"""

from fastapi import APIRouter

from app.config import get_settings

settings = get_settings()
router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health check")
async def health() -> dict:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
