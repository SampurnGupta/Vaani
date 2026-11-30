"""Live STT provider backed by Sarvam AI (saaras:v4) — in-memory only, zero audio persisted."""

from __future__ import annotations

import asyncio
import io

from sarvamai import SarvamAI

from app.providers.stt.base import TranscriptEvent


class STTProviderError(Exception):
    """Structured error from the STT provider for graceful UI fallback."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class LiveSTTProvider:
    """Sarvam AI STT adapter using chunked REST transcription (saaras:v4)."""

    mode: str = "live"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def _transcribe_sync(self, audio_bytes: bytes, lang: str, filename: str = "chunk.webm") -> str:
        buf = io.BytesIO(audio_bytes)
        buf.name = filename
        client = SarvamAI(api_subscription_key=self._api_key)
        response = client.speech_to_text.transcribe(
            file=buf,
            model="saaras:v4",
            mode="codemix",
            language_code=lang or "en-IN",
        )
        return str(getattr(response, "transcript", "") or "").strip()

    async def transcribe_chunk(
        self, audio_bytes: bytes, lang: str, filename: str = "chunk.webm"
    ) -> list[TranscriptEvent]:
        if not self._api_key:
            raise STTProviderError(401, "STT API key is not configured.")
        if not audio_bytes:
            return []

        try:
            text = await asyncio.to_thread(self._transcribe_sync, audio_bytes, lang, filename)
        except Exception as exc:
            status = int(getattr(exc, "status_code", 502) or 502)
            if status in (401, 403):
                raise STTProviderError(status, "STT key rejected or invalid. You can use a sample consultation instead.") from exc
            if status == 429:
                raise STTProviderError(429, "STT quota or rate limit reached. You can use a sample consultation instead.") from exc
            raise STTProviderError(status, "Speech recognition temporarily unavailable. Try again or use a sample consultation.") from exc

        if not text:
            return []

        return [
            TranscriptEvent(
                kind="final",
                segment_id=0,
                speaker="unknown",
                text=text,
                lang=lang,
                t_start=0.0,
                t_end=0.0,
            )
        ]
