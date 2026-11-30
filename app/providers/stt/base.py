"""Speech-to-text provider interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TranscriptEvent:
    """Single transcript update emitted by an STT provider."""

    kind: str  # "partial" | "final" | "error"
    segment_id: int
    speaker: str  # "doctor" | "patient" | "unknown"
    text: str
    lang: str
    t_start: float
    t_end: float


class STTProvider(Protocol):
    """Interface for speech-to-text providers."""

    mode: str

    async def transcribe_chunk(self, audio_bytes: bytes, lang: str) -> list[TranscriptEvent]:
        """Transcribe an audio chunk into transcript events."""
        ...
