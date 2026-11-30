"""FastAPI application entrypoint for Vaani."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routes.health import router as health_router
from app.routes.intent import router as intent_router
from app.routes.otp import router as otp_router
from app.routes.patients import router as patients_router
from app.routes.report import router as report_router
from app.routes.stt import router as stt_router
from app.routes.visits import router as visits_router
from app.seed import run_seed

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema and seed synthetic data if DB is empty."""
    run_seed(only_if_empty=True)
    yield


app = FastAPI(
    title="Vaani",
    description="Voice-first consultation memory for clinics with no EMR.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(intent_router)
app.include_router(otp_router)
app.include_router(patients_router)
app.include_router(stt_router)
app.include_router(visits_router)
app.include_router(report_router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_home() -> FileResponse:
    """Serve the universal Vaani homepage."""
    return FileResponse(STATIC_DIR / "home.html")


@app.get("/console", include_in_schema=False)
def serve_console() -> FileResponse:
    """Serve the 4-state Vaani doctor console."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/ui", include_in_schema=False)
def serve_ui_gallery() -> FileResponse:
    """Serve the hidden UI component gallery for design review."""
    return FileResponse(STATIC_DIR / "ui.html")
