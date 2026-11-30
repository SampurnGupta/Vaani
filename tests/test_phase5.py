"""Phase 5 tests: pre-visit brief, deterministic story dates, cache, isolation, and Groq config."""

from __future__ import annotations

import re
import time
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import app
from app.seed import run_seed
from app.services.brief import DISCLAIMER, build_deterministic_story


def test_groq_api_key_enables_live_llm(monkeypatch) -> None:
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-placeholder")
    settings = load_settings()
    assert settings.modes.llm == "live"
    assert settings.llm_provider == "groq"


def test_deterministic_story_cites_dates_for_every_visit() -> None:
    visits = [
        {
            "started_at": "2026-11-27T10:00:00+00:00",
            "structured_json": '{"symptoms":[{"text":"mild fever"}],"medicines":[{"name":"Dolo","strength":"650 mg"}]}',
        },
        {
            "started_at": "2026-11-10T10:00:00+00:00",
            "structured_json": '{"symptoms":[{"text":"acidity"}],"medicines":[]}',
        },
    ]
    story = build_deterministic_story("Aarav Sharma", visits)
    lines = story.splitlines()
    assert lines[-1] == DISCLAIMER
    for line in lines[:-1]:
        assert re.match(r"^\[\d{4}-\d{2}-\d{2}\]", line), f"Missing date citation in: {line}"


def test_seeded_patient_a_brief_cached_isolated_and_verbatim(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase5_brief.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    ver = client.post(
        "/api/otp/verify",
        json={"challenge_id": req["challenge_id"], "code": req["demo_code"]},
    ).json()
    token = ver["session_token"]

    t0 = time.monotonic()
    res1 = client.get(
        "/api/patients/+919876543210/brief",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["visit_count"] == 3
    assert len(body1["ongoing_medicines"]) >= 1
    assert body1["follow_up_due"] is not None
    assert "Meera Nair" not in res1.text
    assert "Cetirizine" not in res1.text
    # Verbatim Devanagari quote preserved
    assert "हल्का बुखार वापस आया है और कमजोरी लग रही है।" in res1.text

    # Second call uses brief_cache and finishes fast
    res2 = client.get(
        "/api/patients/+919876543210/brief",
        headers={"Authorization": f"Bearer {token}"},
    )
    elapsed = time.monotonic() - t0
    assert res2.status_code == 200
    assert res2.json()["cached"] is True
    assert elapsed < 2.0


def test_new_patient_with_current_unapproved_visit_shows_first_visit(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase5_new_brief.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    req = client.post("/api/otp/request", json={"phone": "9988776611"}).json()
    ver = client.post(
        "/api/otp/verify",
        json={
            "challenge_id": req["challenge_id"],
            "code": req["demo_code"],
            "name": "New Patient",
            "consent": True,
        },
    ).json()
    headers = {"Authorization": f"Bearer {ver['session_token']}"}
    # Even after creating today's unapproved visit, brief must say first visit
    client.post("/api/visits", json={"phone": "9988776611"}, headers=headers)
    brief = client.get("/api/patients/+919988776611/brief", headers=headers).json()
    assert brief["visit_count"] == 0
    assert brief["last_visit"] is None
    assert "First visit" in brief["summary"]
