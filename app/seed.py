"""Idempotent synthetic seed data for Vaani prototype."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from app.db import db_session, init_db, is_db_empty


def _iso_days_ago(days: int) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days)
    return dt.replace(microsecond=0).isoformat()


def seed_data(conn: sqlite3.Connection) -> None:
    """Insert synthetic clinic, patients, and visits idempotently."""
    existing_clinic = conn.execute("SELECT id FROM clinics WHERE name = ?", ("Vaani Demo Clinic",)).fetchone()
    if existing_clinic is None:
        conn.execute(
            "INSERT INTO clinics (name, doctor_name) VALUES (?, ?)",
            ("Vaani Demo Clinic", "Dr. Demo"),
        )

    patients_spec = [
        {
            "phone": "+919876543210",
            "name": "Aarav Sharma (Synthetic)",
            "preferred_language": "hi-IN",
            "consent_at": _iso_days_ago(45),
            "created_at": _iso_days_ago(45),
        },
        {
            "phone": "+919123456780",
            "name": "Meera Nair (Synthetic)",
            "preferred_language": "en-IN",
            "consent_at": _iso_days_ago(14),
            "created_at": _iso_days_ago(14),
        },
    ]

    patient_ids: dict[str, int] = {}
    for p in patients_spec:
        row = conn.execute("SELECT id FROM patients WHERE phone = ?", (p["phone"],)).fetchone()
        if row is None:
            cur = conn.execute(
                "INSERT INTO patients (phone, name, preferred_language, consent_at, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (p["phone"], p["name"], p["preferred_language"], p["consent_at"], p["created_at"]),
            )
            patient_ids[p["phone"]] = int(cur.lastrowid)
        else:
            patient_ids[p["phone"]] = int(row["id"])

    # Seed Patient A: 3 prior visits (recurring seasonal fever & acidity)
    a_id = patient_ids["+919876543210"]
    existing_a_visits = conn.execute("SELECT COUNT(*) AS c FROM visits WHERE patient_id = ?", (a_id,)).fetchone()
    if existing_a_visits is not None and int(existing_a_visits["c"]) == 0:
        visits_a = [
            {
                "started_at": _iso_days_ago(45),
                "ended_at": _iso_days_ago(45),
                "approved_at": _iso_days_ago(45),
                "report_token": "demo-seed-aarav-v1",
                "report_language": "hi-IN",
                "transcript": [
                    {"id": 1, "speaker": "doctor", "text": "Namaste Aarav ji, kya takleef hai?", "lang": "hi-IN", "t_start": 0.0, "t_end": 2.5},
                    {"id": 2, "speaker": "patient", "text": "मुझे दो दिन से बुखार और खांसी है।", "lang": "hi-IN", "t_start": 2.6, "t_end": 5.5},
                    {"id": 3, "speaker": "doctor", "text": "Take Paracetamol 500 mg after food twice a day for 3 days.", "lang": "en-IN", "t_start": 5.6, "t_end": 9.2},
                ],
                "structured": {
                    "language": "hi-IN",
                    "symptoms": [
                        {"text": "fever and cough for 2 days", "patient_quote": "मुझे दो दिन से बुखार और खांसी है।", "duration": "2 days", "source_segment_ids": [2], "needs_review": False}
                    ],
                    "diagnosis_stated": "seasonal viral fever",
                    "medicines": [
                        {
                            "name": "Paracetamol",
                            "strength": "500 mg",
                            "dose": "1 tablet",
                            "schedule": {"morning": True, "afternoon": False, "night": True},
                            "food": "after",
                            "frequency_text": "twice a day",
                            "duration_days": 3,
                            "extra_instructions": None,
                            "source_segment_ids": [3],
                            "needs_review": False,
                            "name_matched_in_list": True,
                        }
                    ],
                    "precautions": [{"text": "Drink warm water and rest", "source_segment_ids": [3]}],
                    "tests_advised": [],
                    "follow_up": {"when_text": "if fever persists after 3 days", "date": None, "source_segment_ids": [3]},
                },
            },
            {
                "started_at": _iso_days_ago(20),
                "ended_at": _iso_days_ago(20),
                "approved_at": _iso_days_ago(20),
                "report_token": "demo-seed-aarav-v2",
                "report_language": "hi-IN",
                "transcript": [
                    {"id": 1, "speaker": "doctor", "text": "How are you feeling now?", "lang": "en-IN", "t_start": 0.0, "t_end": 2.0},
                    {"id": 2, "speaker": "patient", "text": "पेट में जलन और एसिडिटी हो रही है सुबह से।", "lang": "hi-IN", "t_start": 2.1, "t_end": 5.0},
                    {"id": 3, "speaker": "doctor", "text": "Take Pantoprazole 40 mg morning before breakfast for 14 days.", "lang": "en-IN", "t_start": 5.1, "t_end": 9.0},
                ],
                "structured": {
                    "language": "hi-IN",
                    "symptoms": [
                        {"text": "acidity and burning sensation in stomach", "patient_quote": "पेट में जलन और एसिडिटी हो रही है सुबह से।", "duration": "since morning", "source_segment_ids": [2], "needs_review": False}
                    ],
                    "diagnosis_stated": "gastritis / acidity",
                    "medicines": [
                        {
                            "name": "Pantoprazole",
                            "strength": "40 mg",
                            "dose": "1 tablet",
                            "schedule": {"morning": True, "afternoon": False, "night": False},
                            "food": "before",
                            "frequency_text": "once daily before breakfast",
                            "duration_days": 14,
                            "extra_instructions": None,
                            "source_segment_ids": [3],
                            "needs_review": False,
                            "name_matched_in_list": True,
                        }
                    ],
                    "precautions": [{"text": "Avoid spicy and oily food", "source_segment_ids": [3]}],
                    "tests_advised": [],
                    "follow_up": {"when_text": "after 2 weeks", "date": None, "source_segment_ids": [3]},
                },
            },
            {
                "started_at": _iso_days_ago(3),
                "ended_at": _iso_days_ago(3),
                "approved_at": _iso_days_ago(3),
                "report_token": "demo-seed-aarav-v3",
                "report_language": "hi-IN",
                "transcript": [
                    {"id": 1, "speaker": "patient", "text": "हल्का बुखार वापस आया है और कमजोरी लग रही है।", "lang": "hi-IN", "t_start": 0.0, "t_end": 3.4},
                    {"id": 2, "speaker": "doctor", "text": "Continue Pantoprazole 40 mg morning before food for 10 days, and take Dolo 650 mg if fever.", "lang": "en-IN", "t_start": 3.5, "t_end": 8.0},
                    {"id": 3, "speaker": "doctor", "text": "Come back for follow-up in 5 days.", "lang": "en-IN", "t_start": 8.1, "t_end": 10.5},
                ],
                "structured": {
                    "language": "hi-IN",
                    "symptoms": [
                        {"text": "mild recurring fever and weakness", "patient_quote": "हल्का बुखार वापस आया है और कमजोरी लग रही है।", "duration": None, "source_segment_ids": [1], "needs_review": False}
                    ],
                    "diagnosis_stated": "recurring seasonal fever",
                    "medicines": [
                        {
                            "name": "Pantoprazole",
                            "strength": "40 mg",
                            "dose": "1 tablet",
                            "schedule": {"morning": True, "afternoon": False, "night": False},
                            "food": "before",
                            "frequency_text": "once daily",
                            "duration_days": 10,
                            "extra_instructions": None,
                            "source_segment_ids": [2],
                            "needs_review": False,
                            "name_matched_in_list": True,
                        },
                        {
                            "name": "Dolo",
                            "strength": "650 mg",
                            "dose": "1 tablet",
                            "schedule": {"morning": False, "afternoon": False, "night": False},
                            "food": "after",
                            "frequency_text": "as needed for fever",
                            "duration_days": 5,
                            "extra_instructions": "Take only if fever rises",
                            "source_segment_ids": [2],
                            "needs_review": False,
                            "name_matched_in_list": True,
                        },
                    ],
                    "precautions": [{"text": "Stay hydrated and take adequate rest", "source_segment_ids": [2]}],
                    "tests_advised": [],
                    "follow_up": {"when_text": "in 5 days", "date": _iso_days_ago(-2)[:10], "source_segment_ids": [3]},
                },
            },
        ]
        for v in visits_a:
            conn.execute(
                "INSERT INTO visits (patient_id, started_at, ended_at, transcript_json, structured_json, approved_at, report_token, report_language) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    a_id,
                    v["started_at"],
                    v["ended_at"],
                    json.dumps(v["transcript"], ensure_ascii=False),
                    json.dumps(v["structured"], ensure_ascii=False),
                    v["approved_at"],
                    v["report_token"],
                    v["report_language"],
                ),
            )

    # Seed Patient B: 1 prior visit
    b_id = patient_ids["+919123456780"]
    existing_b_visits = conn.execute("SELECT COUNT(*) AS c FROM visits WHERE patient_id = ?", (b_id,)).fetchone()
    if existing_b_visits is not None and int(existing_b_visits["c"]) == 0:
        transcript_b = [
            {"id": 1, "speaker": "patient", "text": "I have had a dry cough and throat irritation since yesterday.", "lang": "en-IN", "t_start": 0.0, "t_end": 3.0},
            {"id": 2, "speaker": "doctor", "text": "Take Cetirizine 10 mg at night after food for 5 days and do warm salt-water gargles.", "lang": "en-IN", "t_start": 3.1, "t_end": 7.5},
        ]
        structured_b = {
            "language": "en-IN",
            "symptoms": [
                {"text": "dry cough and throat irritation", "patient_quote": "I have had a dry cough and throat irritation since yesterday.", "duration": "1 day", "source_segment_ids": [1], "needs_review": False}
            ],
            "diagnosis_stated": "allergic pharyngitis",
            "medicines": [
                {
                    "name": "Cetirizine",
                    "strength": "10 mg",
                    "dose": "1 tablet",
                    "schedule": {"morning": False, "afternoon": False, "night": True},
                    "food": "after",
                    "frequency_text": "once at night",
                    "duration_days": 5,
                    "extra_instructions": None,
                    "source_segment_ids": [2],
                    "needs_review": False,
                    "name_matched_in_list": True,
                }
            ],
            "precautions": [{"text": "Do warm salt-water gargles twice daily", "source_segment_ids": [2]}],
            "tests_advised": [],
            "follow_up": {"when_text": "after 5 days if cough continues", "date": None, "source_segment_ids": [2]},
        }
        conn.execute(
            "INSERT INTO visits (patient_id, started_at, ended_at, transcript_json, structured_json, approved_at, report_token, report_language) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                b_id,
                _iso_days_ago(14),
                _iso_days_ago(14),
                json.dumps(transcript_b, ensure_ascii=False),
                json.dumps(structured_b, ensure_ascii=False),
                _iso_days_ago(14),
                "demo-seed-meera-v1",
                "en-IN",
            ),
        )


def run_seed(db_path: str | None = None, only_if_empty: bool = False) -> None:
    """Initialize schema and seed synthetic data."""
    init_db(db_path)
    with db_session(db_path) as conn:
        if only_if_empty and not is_db_empty(conn):
            return
        seed_data(conn)


if __name__ == "__main__":
    run_seed()
    print("Seeded synthetic clinic, patients, and visits.")
