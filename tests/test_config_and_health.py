"""Phase 0 tests: config mode computation, health, config, and main shell."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import app


def test_default_modes_are_all_demo(monkeypatch) -> None:
    for var in (
        "DEMO_MODE",
        "STT_API_KEY",
        "SARVAM_API_KEY",
        "LLM_API_KEY",
        "GROQ_API_KEY",
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_WHATSAPP_FROM",
    ):
        monkeypatch.delenv(var, raising=False)

    settings = load_settings()
    assert settings.modes.as_dict() == {
        "stt": "demo",
        "llm": "demo",
        "otp": "demo",
        "messaging": "demo",
    }
    assert not settings.modes.any_live


def test_stt_key_flips_only_stt_to_live(monkeypatch) -> None:
    for var in (
        "DEMO_MODE",
        "LLM_API_KEY",
        "GROQ_API_KEY",
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_WHATSAPP_FROM",
    ):
        monkeypatch.delenv(var, raising=False)

    monkeypatch.setenv("STT_API_KEY", "test-stt-placeholder")
    settings = load_settings()
    assert settings.modes.as_dict() == {
        "stt": "live",
        "llm": "demo",
        "otp": "demo",
        "messaging": "demo",
    }
    assert settings.modes.any_live


def test_demo_mode_flag_overrides_keys(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv("STT_API_KEY", "test-stt-placeholder")
    monkeypatch.setenv("LLM_API_KEY", "test-llm-placeholder")

    settings = load_settings()
    assert settings.modes.as_dict() == {
        "stt": "demo",
        "llm": "demo",
        "otp": "demo",
        "messaging": "demo",
    }


def test_health_and_config_endpoints(monkeypatch) -> None:
    monkeypatch.delenv("STT_API_KEY", raising=False)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("DEMO_MODE", raising=False)

    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["service"] == "vaani"
    assert body["modes"] == {
        "stt": "demo",
        "llm": "demo",
        "otp": "demo",
        "messaging": "demo",
    }

    cfg = client.get("/api/config")
    assert cfg.status_code == 200
    cfg_body = cfg.json()
    assert cfg_body["demo_mode"] is True
    assert len(cfg_body["languages"]) >= 2
    assert "stt" in cfg_body["notices"]


def test_index_serves_vaani_shell() -> None:
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    assert "Vaani" in res.text
    assert "Demo mode" in res.text
