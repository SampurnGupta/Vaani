"""Phase 4 tests: OTP request/verify, 5-attempt lock, expiry, consent, and session auth."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import db_session
from app.main import app
from app.seed import run_seed


def test_brief_requires_session_and_enforces_phone_match(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase4_auth.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    run_seed(db_path=db_file)
    client = TestClient(app)

    # 1. No session -> 401
    no_auth = client.get("/api/patients/+919876543210/brief")
    assert no_auth.status_code == 401

    # 2. Verify OTP for Patient B (+919123456780)
    req_b = client.post("/api/otp/request", json={"phone": "9123456780"})
    assert req_b.status_code == 200
    b_data = req_b.json()
    ver_b = client.post(
        "/api/otp/verify",
        json={"challenge_id": b_data["challenge_id"], "code": b_data["demo_code"]},
    )
    assert ver_b.status_code == 200
    token_b = ver_b.json()["session_token"]

    # Session B accessing Patient A -> 403
    wrong_phone = client.get(
        "/api/patients/+919876543210/brief",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert wrong_phone.status_code == 403

    # Session B accessing Patient B -> 200
    right_phone = client.get(
        "/api/patients/+919123456780/brief",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert right_phone.status_code == 200

    # 3. Expired session -> 401
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).replace(microsecond=0).isoformat()
    with db_session(db_file) as conn:
        conn.execute("UPDATE sessions SET expires_at = ? WHERE token = ?", (past, token_b))

    expired = client.get(
        "/api/patients/+919123456780/brief",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert expired.status_code == 401


def test_otp_wrong_code_locks_after_five_attempts(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase4_lock.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    run_seed(db_path=db_file)
    client = TestClient(app)

    req = client.post("/api/otp/request", json={"phone": "9876543210"}).json()
    cid = req["challenge_id"]
    wrong_code = "000000" if req["demo_code"] != "000000" else "111111"

    for i in range(4):
        res = client.post("/api/otp/verify", json={"challenge_id": cid, "code": wrong_code})
        assert res.status_code == 400, f"Attempt {i+1} should be 400"

    # 5th wrong attempt locks with 429
    res5 = client.post("/api/otp/verify", json={"challenge_id": cid, "code": wrong_code})
    assert res5.status_code == 429

    # Even right code after lock is rejected
    res_after = client.post("/api/otp/verify", json={"challenge_id": cid, "code": req["demo_code"]})
    assert res_after.status_code == 429


def test_new_patient_consent_and_returning_no_duplicate(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "phase4_new.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    run_seed(db_path=db_file)
    client = TestClient(app)

    # New patient without consent -> 422
    req1 = client.post("/api/otp/request", json={"phone": "9988776655"}).json()
    no_consent = client.post(
        "/api/otp/verify",
        json={
            "challenge_id": req1["challenge_id"],
            "code": req1["demo_code"],
            "name": "Priya Verma (Synthetic)",
            "consent": False,
        },
    )
    assert no_consent.status_code == 422

    # With consent -> creates patient with consent_at
    with_consent = client.post(
        "/api/otp/verify",
        json={
            "challenge_id": req1["challenge_id"],
            "code": req1["demo_code"],
            "name": "Priya Verma (Synthetic)",
            "consent": True,
        },
    )
    assert with_consent.status_code == 200
    body = with_consent.json()
    assert body["is_new"] is True
    assert body["patient"]["consent_at"] is not None

    # Returning patient verify -> is_new False, no duplicate row
    req2 = client.post("/api/otp/request", json={"phone": "9988776655"}).json()
    ret = client.post(
        "/api/otp/verify",
        json={"challenge_id": req2["challenge_id"], "code": req2["demo_code"]},
    )
    assert ret.status_code == 200
    assert ret.json()["is_new"] is False

    with db_session(db_file) as conn:
        cnt = conn.execute("SELECT COUNT(*) AS c FROM patients WHERE phone = '+919988776655'").fetchone()["c"]
    assert cnt == 1
