"""Demo STT provider serving bundled sample consultations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.providers.stt.base import TranscriptEvent

SAMPLES_DIR = Path(__file__).resolve().parents[3] / "data" / "demo_transcripts"


def load_sample_consultation(lang: str = "en-IN") -> dict[str, Any]:
    """Load a bundled sample consultation matching the requested language."""
    filename = "hi_acidity.json" if lang.startswith("hi") else "en_fever.json"
    path = SAMPLES_DIR / filename
    if not path.exists():
        return {"id": "empty", "title": "Sample", "language": lang, "phone_spoken": "9876543210", "segments": []}
    return json.loads(path.read_text(encoding="utf-8"))


class DemoSTTProvider:
    """Demo-mode STT provider returning deterministic sample events."""

    mode: str = "demo"

    async def transcribe_chunk(self, audio_bytes: bytes, lang: str) -> list[TranscriptEvent]:
        sample = load_sample_consultation(lang)
        segments = sample.get("segments", [])
        if not segments:
            return []
        first = segments[0]
        return [
            TranscriptEvent(
                kind="final",
                segment_id=int(first["id"]),
                speaker=str(first["speaker"]),
                text=str(first["text"]),
                lang=str(first.get("lang", lang)),
                t_start=float(first.get("t_start", 0.0)),
                t_end=float(first.get("t_end", 2.0)),
            )
        ]
