"""Phase 6 tests: visit creation, transcript saving, and LLM speaker labelling."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.seed import run_seed


def test_create_visit_and_save_transcript_requires_session(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase6_visits.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    # Unauthenticated visit creation -> 401
    no_auth = client.post("/api/visits", json={"phone": "9876543210"})
    assert no_auth.status_code == 401

    # Authenticate Patient A
    req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    ver = client.post(
        "/api/otp/verify",
        json={"challenge_id": req["challenge_id"], "code": req["demo_code"]},
    ).json()
    token = ver["session_token"]

    # Create visit
    created = client.post(
        "/api/visits",
        json={"phone": "9876543210", "report_language": "hi-IN"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert created.status_code == 200
    visit_id = created.json()["visit_id"]

    # Save transcript segments
    segments = [
        {"id": 1, "speaker": "doctor", "text": "What brings you in?", "lang": "en-IN", "t_start": 0.0, "t_end": 2.0},
        {"id": 2, "speaker": "patient", "text": "Fever for 2 days.", "lang": "en-IN", "t_start": 2.1, "t_end": 4.0},
    ]
    saved = client.post(
        f"/api/visits/{visit_id}/transcript",
        json={"segments": segments, "ended": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert saved.status_code == 200
    body = saved.json()
    assert len(body["segments"]) == 2
    assert body["ended_at"] is not None


def test_speaker_labelling_uses_llm_when_live_and_unknown(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase6_label.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    run_seed(db_path=db_file)
    client = TestClient(app)

    async def fake_complete_json(self, system_prompt: str, user_prompt: str):
        return {"labels": [{"id": 1, "speaker": "doctor"}, {"id": 2, "speaker": "patient"}]}

    monkeypatch.setattr("app.routes.visits.LiveLLMProvider.complete_json", fake_complete_json)

    req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    ver = client.post(
        "/api/otp/verify",
        json={"challenge_id": req["challenge_id"], "code": req["demo_code"]},
    ).json()
    token = ver["session_token"]

    visit_id = client.post(
        "/api/visits",
        json={"phone": "9876543210"},
        headers={"Authorization": f"Bearer {token}"},
    ).json()["visit_id"]

    saved = client.post(
        f"/api/visits/{visit_id}/transcript",
        json={
            "segments": [
                {"id": 1, "speaker": "unknown", "text": "Take Dolo 650 mg.", "lang": "en-IN"},
                {"id": 2, "speaker": "unknown", "text": "I have fever.", "lang": "en-IN"},
            ],
            "ended": True,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert saved.status_code == 200
    segs = saved.json()["segments"]
    assert segs[0]["speaker"] == "doctor"
    assert segs[1]["speaker"] == "patient"
