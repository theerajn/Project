"""
FastAPI application factory with lifespan, middleware and routers.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import health, reminders
from app.config import get_settings
from app.database import init_db
from app.logger import setup_logger
from app.scheduler import start_scheduler, stop_scheduler

settings = get_settings()
logger = setup_logger("main")


# ─── Lifespan ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown logic."""
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)

    # Create DB tables (dev convenience — prefer Alembic in production)
    await init_db()
    logger.info("Database tables verified / created")

    # Start background scheduler
    start_scheduler()

    yield  # ← app runs here

    # Graceful shutdown
    stop_scheduler()
    logger.info("Shutdown complete")


# ─── App Factory ──────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Production-ready IRCTC ticket booking reminder system. "
            "Sends email/SMS alerts at 48h, 24h and 12h before the IRCTC booking window opens."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Global exception handlers ─────────────────────────────────────────────

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        logger.warning("ValueError: %s | path=%s", exc, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"success": False, "message": str(exc), "data": None},
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled exception: %s | path=%s", exc, request.url.path, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "message": "Internal server error.", "data": None},
        )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(reminders.router, prefix="/api/v1")

    # ── Web UI ────────────────────────────────────────────────────────────────
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_ui():
        return FileResponse("app/static/index.html")

    return app


app = create_app()
