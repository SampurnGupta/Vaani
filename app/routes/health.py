"""Health and runtime configuration endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import load_settings

router = APIRouter(prefix="/api", tags=["system"])


class HealthResponse(BaseModel):
    status: str
    service: str
    modes: dict[str, str]


class LanguageOption(BaseModel):
    code: str
    label: str


class ConfigResponse(BaseModel):
    demo_mode: bool
    modes: dict[str, str]
    languages: list[LanguageOption]
    notices: dict[str, str]


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return service health and active provider modes."""
    settings = load_settings()
    return HealthResponse(
        status="ok",
        service="vaani",
        modes=settings.modes.as_dict(),
    )


@router.get("/config", response_model=ConfigResponse)
def get_config() -> ConfigResponse:
    """Return UI configuration, enabled languages, and mode badges."""
    settings = load_settings()
    modes = settings.modes.as_dict()
    notices: dict[str, str] = {}
    if modes["stt"] == "demo":
        notices["stt"] = "STT key not set: using sample consultations"
    if modes["llm"] == "demo":
        notices["llm"] = "LLM key not set: using deterministic summaries"
    if modes["messaging"] == "demo":
        notices["messaging"] = "WhatsApp key not set: using wa.me link + preview"
    if modes["otp"] == "demo":
        notices["otp"] = "Demo OTP: shown on simulated patient phone"

    return ConfigResponse(
        demo_mode=not settings.modes.any_live,
        modes=modes,
        languages=[LanguageOption(**lang) for lang in settings.languages],
        notices=notices,
    )
