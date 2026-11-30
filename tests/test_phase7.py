"""Phase 7 tests: 5 extraction fixtures, repair retry, diff, and 409 pre-approval guard."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.seed import run_seed
from app.services.diff import diff_medicines
from app.services.extraction import VisitExtraction, extract_visit_data, post_process_extraction


def test_five_transcript_fixtures_schema_and_safety(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")

    # 1. English sample
    en_data = json.loads(Path("data/demo_transcripts/en_fever.json").read_text(encoding="utf-8"))
    en_ext = asyncio.run(extract_visit_data(en_data["segments"], "en-IN"))
    assert en_ext.medicines[0].name == "Paracetamol"
    assert en_ext.medicines[0].name_matched_in_list is True

    # 2. Hinglish sample
    hi_data = json.loads(Path("data/demo_transcripts/hi_acidity.json").read_text(encoding="utf-8"))
    hi_ext = asyncio.run(extract_visit_data(hi_data["segments"], "hi-IN"))
    assert len(hi_ext.medicines) == 2
    assert hi_ext.medicines[1].duration_days is None

    # 3. Ambiguous dose (missing duration & dose -> needs_review=True, missing facts null)
    amb = post_process_extraction(
        VisitExtraction.model_validate(
            {
                "language": "en-IN",
                "symptoms": [{"text": "headache", "source_segment_ids": [1]}],
                "medicines": [{"name": "Paracetamol", "source_segment_ids": [2]}],
            }
        ),
        {1, 2},
    )
    assert amb.medicines[0].dose is None
    assert amb.medicines[0].duration_days is None
    assert amb.medicines[0].needs_review is True

    # 4. No medicines transcript -> zero invented medicines
    no_meds = asyncio.run(
        extract_visit_data(
            [
                {"id": 1, "speaker": "patient", "text": "I feel tired since yesterday.", "lang": "en-IN"},
                {"id": 2, "speaker": "doctor", "text": "Rest and drink water.", "lang": "en-IN"},
            ],
            "en-IN",
        )
    )
    assert no_meds.medicines == []

    # 5. Misspelled drug -> name_matched_in_list=False, needs_review=True
    misspelled = post_process_extraction(
        VisitExtraction.model_validate(
            {
                "language": "en-IN",
                "medicines": [
                    {
                        "name": "Paracetmol",
                        "dose": "1 tablet",
                        "duration_days": 3,
                        "source_segment_ids": [1],
                    }
                ],
            }
        ),
        {1},
    )
    assert misspelled.medicines[0].name_matched_in_list is False
    assert misspelled.medicines[0].needs_review is True


def test_llm_extraction_repair_retry(monkeypatch) -> None:
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")

    calls = {"n": 0}

    async def fake_complete_json(self, system_prompt: str, user_prompt: str):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"medicines": "invalid-type"}
        return {
            "language": "en-IN",
            "symptoms": [{"text": "fever", "source_segment_ids": [1]}],
            "medicines": [],
        }

    monkeypatch.setattr("app.services.extraction.LiveLLMProvider.complete_json", fake_complete_json)
    ext = asyncio.run(extract_visit_data([{"id": 1, "speaker": "patient", "text": "Fever"}], "en-IN"))
    assert calls["n"] == 2
    assert ext.symptoms[0].text == "fever"


def test_diff_medicines_added_stopped_changed_unchanged() -> None:
    prev = [
        {"name": "Pantoprazole", "strength": "40 mg", "dose": "1 tablet", "duration_days": 14},
        {"name": "Paracetamol", "strength": "500 mg", "dose": "1 tablet", "duration_days": 3},
        {"name": "Cetirizine", "strength": "10 mg", "dose": "1 tablet", "duration_days": 5},
    ]
    curr = [
        {"name": "Pantoprazole", "strength": "40 mg", "dose": "1 tablet", "duration_days": 14},  # unchanged
        {"name": "Paracetamol", "strength": "500 mg", "dose": "1 tablet", "duration_days": 5},   # changed
        {"name": "Dolo", "strength": "650 mg", "dose": "1 tablet", "duration_days": 3},          # added
    ]
    d = diff_medicines(curr, prev)
    assert [m["name"] for m in d["added"]] == ["Dolo"]
    assert [m["name"] for m in d["stopped"]] == ["Cetirizine"]
    assert [c["current"]["name"] for c in d["changed"]] == ["Paracetamol"]
    assert [m["name"] for m in d["unchanged"]] == ["Pantoprazole"]


def test_report_and_send_return_409_before_approval(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase7_409.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    token = client.post(
        "/api/otp/verify",
        json={"challenge_id": req["challenge_id"], "code": req["demo_code"]},
    ).json()["session_token"]
    headers = {"Authorization": f"Bearer {token}"}

    visit_id = client.post("/api/visits", json={"phone": "9876543210"}, headers=headers).json()["visit_id"]
    en_data = json.loads(Path("data/demo_transcripts/en_fever.json").read_text(encoding="utf-8"))
    client.post(f"/api/visits/{visit_id}/transcript", json={"segments": en_data["segments"]}, headers=headers)
    client.post(f"/api/visits/{visit_id}/extract", headers=headers)

    # Before approval -> 409
    assert client.get(f"/api/visits/{visit_id}/report", headers=headers).status_code == 409
    assert client.post(f"/api/visits/{visit_id}/send", json={"channel": "whatsapp"}, headers=headers).status_code == 409

    # Approve -> 200
    app_res = client.post(f"/api/visits/{visit_id}/approve", headers=headers)
    assert app_res.status_code == 200
    assert len(app_res.json()["report_token"]) >= 20

    # After approval -> 200
    assert client.get(f"/api/visits/{visit_id}/report", headers=headers).status_code == 200
    assert client.post(f"/api/visits/{visit_id}/send", json={"channel": "whatsapp"}, headers=headers).status_code == 200
