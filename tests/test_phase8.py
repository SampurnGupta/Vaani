"""Phase 8 tests: public /r/{token}, translation drug/number preservation, and E2E Demo flow."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.seed import run_seed
from app.services.report import translate_report_data


def test_public_report_accessible_without_login(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase8_pub.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    html = client.get("/r/demo-seed-aarav-v3")
    assert html.status_code == 200
    assert "Medicine schedule" in html.text

    api = client.get("/api/r/demo-seed-aarav-v3?lang=hi-IN")
    assert api.status_code == 200
    body = api.json()
    assert body["patient_name"] == "Aarav Sharma (Synthetic)"
    assert "Generated from the recorded visit, approved by Dr. Demo" in body["provenance"]

    missing = client.get("/r/nonexistent-token")
    assert missing.status_code == 404


def test_translation_preserves_drug_names_and_numbers(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")
    sample = json.loads(Path("data/demo_transcripts/en_fever.json").read_text(encoding="utf-8"))
    orig = sample["extraction"]
    translated = asyncio.run(translate_report_data(orig, "hi-IN"))

    orig_meds = [(m["name"], m["strength"], m["duration_days"]) for m in orig["medicines"]]
    trans_meds = [(m["name"], m["strength"], m["duration_days"]) for m in translated["medicines"]]
    assert orig_meds == trans_meds
    assert translated["precautions"][0]["text"] != orig["precautions"][0]["text"]


def test_end_to_end_demo_flow_with_whatsapp_preview(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase8_e2e.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    monkeypatch.setenv("DEMO_MODE", "1")
    run_seed(db_path=db_file)
    client = TestClient(app)

    # 1. Lookup + OTP
    lookup = client.post("/api/patients/lookup", json={"phone": "9876543210"})
    assert lookup.status_code == 200 and lookup.json()["exists"] is True

    otp_req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    otp_ver = client.post(
        "/api/otp/verify",
        json={"challenge_id": otp_req["challenge_id"], "code": otp_req["demo_code"]},
    ).json()
    headers = {"Authorization": f"Bearer {otp_ver['session_token']}"}

    # 2. Brief
    brief = client.get("/api/patients/+919876543210/brief", headers=headers)
    assert brief.status_code == 200 and brief.json()["visit_count"] == 3

    # 3. Create visit + transcript + extract
    visit_id = client.post("/api/visits", json={"phone": "9876543210"}, headers=headers).json()["visit_id"]
    en_sample = json.loads(Path("data/demo_transcripts/en_fever.json").read_text(encoding="utf-8"))
    client.post(f"/api/visits/{visit_id}/transcript", json={"segments": en_sample["segments"]}, headers=headers)
    ext = client.post(f"/api/visits/{visit_id}/extract", headers=headers)
    assert ext.status_code == 200

    # 4. Approve + Send
    app_res = client.post(f"/api/visits/{visit_id}/approve", headers=headers)
    assert app_res.status_code == 200
    report_token = app_res.json()["report_token"]

    send_res = client.post(f"/api/visits/{visit_id}/send", json={"channel": "whatsapp"}, headers=headers)
    assert send_res.status_code == 200
    send_body = send_res.json()
    assert send_body["wa_me_url"].startswith("https://wa.me/919876543210")
    assert report_token in send_body["report_url"]

    # 5. Public report page
    pub = client.get(f"/api/r/{report_token}")
    assert pub.status_code == 200
