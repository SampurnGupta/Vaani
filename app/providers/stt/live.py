"""Live STT provider stub (implemented in Phase 3 after provider docs spike)."""

from __future__ import annotations

from app.providers.stt.base import TranscriptEvent


class LiveSTTProvider:
    """Placeholder for the live STT adapter."""

    mode: str = "live"

    async def transcribe_chunk(self, audio_bytes: bytes, lang: str) -> list[TranscriptEvent]:
        raise NotImplementedError("Live STT provider is not configured yet.")
