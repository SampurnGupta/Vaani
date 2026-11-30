"""Demo STT provider stub (plays bundled sample consultations in Phase 3)."""

from __future__ import annotations

from app.providers.stt.base import TranscriptEvent


class DemoSTTProvider:
    """Demo-mode STT provider returning deterministic sample events."""

    mode: str = "demo"

    async def transcribe_chunk(self, audio_bytes: bytes, lang: str) -> list[TranscriptEvent]:
        return [
            TranscriptEvent(
                kind="final",
                segment_id=1,
                speaker="doctor",
                text="Sample demo transcript line.",
                lang=lang,
                t_start=0.0,
                t_end=1.5,
            )
        ]
