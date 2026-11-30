"""STT chunk transcription, demo sample playback, and spoken phone parsing routes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import load_settings
from app.providers.stt.demo import DemoSTTProvider, load_sample_consultation
from app.providers.stt.live import LiveSTTProvider, STTProviderError
from app.services.phone import extract_spoken_digits, normalize_indian_phone

router = APIRouter(prefix="/api", tags=["stt"])


class PhoneParseRequest(BaseModel):
    text: str


class PhoneParseResponse(BaseModel):
    raw_digits: str
    normalized: str | None
    valid: bool
    reason: str | None = None


@router.post("/phone/parse", response_model=PhoneParseResponse)
def parse_spoken_phone(payload: PhoneParseRequest) -> PhoneParseResponse:
    """Single source of truth for parsing spoken/typed digits into Indian mobile format."""
    digits = extract_spoken_digits(payload.text)
    res = normalize_indian_phone(payload.text)
    return PhoneParseResponse(
        raw_digits=digits,
        normalized=res.normalized,
        valid=res.valid,
        reason=res.reason,
    )


@router.get("/stt/sample")
def get_stt_sample(lang: str = "en-IN") -> dict[str, Any]:
    """Return a bundled sample consultation for progressive Demo mode playback."""
    sample = load_sample_consultation(lang)
    return {
        "mode": "demo",
        "id": sample.get("id"),
        "title": sample.get("title"),
        "language": sample.get("language", lang),
        "phone_spoken": sample.get("phone_spoken", "9876543210"),
        "segments": sample.get("segments", []),
    }


@router.post("/stt/chunk")
async def transcribe_audio_chunk(
    audio: UploadFile = File(...),
    lang: str = Form("en-IN"),
) -> Any:
    """Transcribe an in-memory audio chunk; never persists audio to disk."""
    settings = load_settings()
    audio_bytes = await audio.read()
    filename = audio.filename or "chunk.webm"

    if settings.modes.stt == "demo":
        provider = DemoSTTProvider()
        events = await provider.transcribe_chunk(audio_bytes, lang)
        return {"mode": "demo", "events": [asdict(e) for e in events]}

    live_provider = LiveSTTProvider(api_key=settings.stt_api_key)
    try:
        events = await live_provider.transcribe_chunk(audio_bytes, lang, filename=filename)
        return {"mode": "live", "events": [asdict(e) for e in events]}
    except STTProviderError as err:
        return JSONResponse(
            status_code=err.status_code,
            content={
                "error": err.message,
                "code": err.status_code,
                "fallback_available": True,
            },
        )
