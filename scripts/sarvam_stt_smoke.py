"""Minimal smoke script for Sarvam AI Speech-to-Text (saaras:v4)."""

from __future__ import annotations

import io
import os
import wave

from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()


def make_silent_wav_bytes(duration_sec: float = 0.5, sample_rate: int = 16000) -> io.BytesIO:
    """Create a tiny in-memory WAV buffer (no audio persisted to disk)."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * int(duration_sec * sample_rate))
    buf.seek(0)
    buf.name = "sample.wav"
    return buf


def main() -> None:
    api_key = os.getenv("SARVAM_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("SARVAM_API_KEY is not set in environment or .env")

    client = SarvamAI(api_subscription_key=api_key)
    audio_buf = make_silent_wav_bytes()

    try:
        response = client.speech_to_text.transcribe(
            file=audio_buf,
            model="saaras:v4",
            mode="transcribe",
        )
        print(response)
    except Exception as exc:
        print(f"Sarvam API call returned: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
