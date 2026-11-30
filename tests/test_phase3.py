"""Phase 3 tests: STT sample playback, phone parse endpoint, chunk endpoint, and 401/429 fallback."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.providers.stt.live import STTProviderError


def test_stt_sample_english_and_hinglish() -> None:
    client = TestClient(app)

    en = client.get("/api/stt/sample?lang=en-IN")
    assert en.status_code == 200
    en_body = en.json()
    assert en_body["mode"] == "demo"
    assert len(en_body["segments"]) >= 4

    hi = client.get("/api/stt/sample?lang=hi-IN")
    assert hi.status_code == 200
    hi_body = hi.json()
    assert hi_body["language"] == "hi-IN"
    assert len(hi_body["segments"]) >= 4


def test_phone_parse_endpoint_single_source_of_truth() -> None:
    client = TestClient(app)
    res = client.post("/api/phone/parse", json={"text": "nine double eight seven six five four three two one"})
    assert res.status_code == 200
    body = res.json()
    assert body["valid"] is True
    assert body["normalized"] == "+919887654321"
    assert body["raw_digits"] == "9887654321"


def test_stt_chunk_demo_mode(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")
    client = TestClient(app)
    res = client.post(
        "/api/stt/chunk",
        files={"audio": ("chunk.webm", b"fake-audio-bytes", "audio/webm")},
        data={"lang": "en-IN"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "demo"
    assert len(body["events"]) == 1


@pytest.mark.parametrize("status_code", [401, 429])
def test_stt_chunk_provider_error_returns_friendly_fallback(monkeypatch, status_code: int) -> None:
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.setenv("STT_API_KEY", "fake-live-key")

    async def fake_transcribe(self, audio_bytes: bytes, lang: str, filename: str = "chunk.webm"):
        raise STTProviderError(status_code, f"Simulated {status_code} error")

    monkeypatch.setattr("app.routes.stt.LiveSTTProvider.transcribe_chunk", fake_transcribe)

    client = TestClient(app)
    res = client.post(
        "/api/stt/chunk",
        files={"audio": ("chunk.webm", b"fake-audio-bytes", "audio/webm")},
        data={"lang": "hi-IN"},
    )
    assert res.status_code == status_code
    body = res.json()
    assert body["fallback_available"] is True
    assert "error" in body
