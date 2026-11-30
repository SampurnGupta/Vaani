"""Phase 1 tests: phone parser (25+ cases), medicine check, idempotent seed, and lookup."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import db_session
from app.main import app
from app.seed import run_seed
from app.services.medicine_check import check_medicine_name
from app.services.phone import normalize_indian_phone


@pytest.mark.parametrize(
    ("raw", "expected_valid", "expected_normalized"),
    [
        # Valid typed formats
        ("9876543210", True, "+919876543210"),
        ("+919876543210", True, "+919876543210"),
        ("919876543210", True, "+919876543210"),
        ("09876543210", True, "+919876543210"),
        ("98765 43210", True, "+919876543210"),
        ("+91-98765-43210", True, "+919876543210"),
        ("6000000001", True, "+916000000001"),
        ("7123456789", True, "+917123456789"),
        ("8999999999", True, "+918999999999"),
        # Spoken English
        ("nine eight seven six five four three two one zero", True, "+919876543210"),
        ("nine eight seven six five four three two one oh", True, "+919876543210"),
        ("nine double eight seven six five four three two one", True, "+919887654321"),
        ("nine eight triple five four three two one zero", True, "+919855543210"),
        ("double nine eight seven six five four three two one", True, "+919987654321"),
        ("nine eight seven six five triple zero one two", True, "+919876500012"),
        # Spoken Hindi (Roman)
        ("nau aath saat chhe paanch char teen do ek shunya", True, "+919876543210"),
        ("nau aath saat che panch chaar teen do ek sifar", True, "+919876543210"),
        ("saat ek do teen char paanch chhah saat aath nau", True, "+917123456789"),
        # Spoken Hindi (Devanagari words & numerals)
        ("नौ आठ सात छह पांच चार तीन दो एक शून्य", True, "+919876543210"),
        ("९८७६५४३२१०", True, "+919876543210"),
        # Mixed numerals + words
        ("98 seven six 5432 one zero", True, "+919876543210"),
        ("plus nine one 9876543210", True, "+919876543210"),
        ("nine eight double 7 654321", True, "+919877654321"),
        # Invalid cases
        ("", False, None),
        ("12345", False, None),
        ("5876543210", False, None),  # starts with 5
        ("0123456789", False, None),  # 10 digits starting with 0
        ("98765432109", False, None),  # 11 digits not starting with 0
        ("hello world", False, None),
    ],
)
def test_phone_normalization_and_spoken_parsing(
    raw: str, expected_valid: bool, expected_normalized: str | None
) -> None:
    res = normalize_indian_phone(raw)
    assert res.valid is expected_valid
    assert res.normalized == expected_normalized


def test_medicine_check_flags_and_suggestions() -> None:
    matched, suggestion = check_medicine_name("paracetamol")
    assert matched is True
    assert suggestion is None

    matched_typo, suggestion_typo = check_medicine_name("Paracetmol")
    assert matched_typo is False
    assert suggestion_typo == "Paracetamol"

    matched_unknown, suggestion_unknown = check_medicine_name("XyzUnknownDrug")
    assert matched_unknown is False
    assert suggestion_unknown is None


def test_seed_is_idempotent(tmp_path: Path) -> None:
    db_file = str(tmp_path / "test_vaani.db")
    run_seed(db_path=db_file)
    run_seed(db_path=db_file)

    with db_session(db_file) as conn:
        clinics = conn.execute("SELECT COUNT(*) AS c FROM clinics").fetchone()["c"]
        patients = conn.execute("SELECT COUNT(*) AS c FROM patients").fetchone()["c"]
        visits = conn.execute("SELECT COUNT(*) AS c FROM visits").fetchone()["c"]

    assert clinics == 1
    assert patients == 2
    assert visits == 4


def test_patient_lookup_returns_name_only_no_history(tmp_path: Path, monkeypatch) -> None:
    db_file = str(tmp_path / "lookup_vaani.db")
    monkeypatch.setenv("DATABASE_PATH", db_file)
    run_seed(db_path=db_file)

    client = TestClient(app)

    found = client.post("/api/patients/lookup", json={"phone": "9876543210"})
    assert found.status_code == 200
    body = found.json()
    assert body == {
        "exists": True,
        "normalized_phone": "+919876543210",
        "name": "Aarav Sharma (Synthetic)",
    }
    assert "visits" not in body
    assert "history" not in body

    missing = client.post("/api/patients/lookup", json={"phone": "9999988888"})
    assert missing.status_code == 200
    assert missing.json() == {
        "exists": False,
        "normalized_phone": "+919999988888",
        "name": None,
    }

    invalid = client.post("/api/patients/lookup", json={"phone": "12345"})
    assert invalid.status_code == 422
