"""Phase 9 tests: 20+ English/Hindi/noisy voice intent phrases + /api/intent."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.intent import parse_intent_rules


@pytest.mark.parametrize(
    ("phrase", "context", "expected_intent", "expected_phone", "expected_lang"),
    [
        ("new visit", "start", "new_visit", None, None),
        ("naya visit shuru", "start", "new_visit", None, None),
        ("नया विजिट", "start", "new_visit", None, None),
        ("history for nine eight seven six five four three two one zero", "start", "lookup_history", "+919876543210", None),
        ("purana record 9876543210", "start", "lookup_history", "+919876543210", None),
        ("show history", "start", "lookup_history", None, None),
        ("पिछला इतिहास दिखाओ", "start", "lookup_history", None, None),
        ("start consultation", "start", "start_consultation", None, None),
        ("start visit", "start", "start_consultation", None, None),
        ("shuru karo", "start", "start_consultation", None, None),
        ("end visit", "consult", "end_consultation", None, None),
        ("consultation khatam", "consult", "end_consultation", None, None),
        ("visit khatam", "consult", "end_consultation", None, None),
        ("hello doctor how are you", "consult", "unknown", None, None),
        ("approve report", "review", "approve_report", None, None),
        ("manzoor hai", "review", "approve_report", None, None),
        ("send whatsapp", "review", "send_report", None, None),
        ("report bhej do", "review", "send_report", None, None),
        ("read aloud", "sent", "read_aloud", None, None),
        ("padh kar sunao", "sent", "read_aloud", None, None),
        ("go home", "start", "go_home", None, None),
        ("open console", "home", "open_console", None, None),
        ("go back", "review", "go_back", None, None),
        ("cancel", "start", "cancel", None, None),
        ("switch to hindi", "start", "set_language", None, "hi-IN"),
        ("english please", "start", "set_language", None, "en-IN"),
    ],
)
def test_intent_rules_twenty_plus_phrases(
    phrase: str,
    context: str,
    expected_intent: str,
    expected_phone: str | None,
    expected_lang: str | None,
) -> None:
    res = parse_intent_rules(phrase, context=context)
    assert res.intent == expected_intent
    assert res.phone == expected_phone
    assert res.language == expected_lang


def test_intent_endpoint_demo_mode(monkeypatch) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")
    client = TestClient(app)
    res = client.post("/api/intent", json={"text": "history for 9876543210", "context": "start"})
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "lookup_history"
    assert body["phone"] == "+919876543210"


def test_voice_intake_confirm_and_otp_intents() -> None:
    intake = parse_intent_rules("Hi Vaani, the patient's name is Sam 9876543210", context="start")
    assert intake.intent == "intake_patient"
    assert intake.name == "Sam"
    assert intake.phone == "+919876543210"

    conf = parse_intent_rules("yes confirm", context="start")
    assert conf.intent == "confirm"

    otp = parse_intent_rules("four eight two nine one seven", context="otp")
    assert otp.intent == "otp_code"
    assert otp.otp_code == "482917"

    wa = parse_intent_rules("WhatsApp it", context="review")
    assert wa.intent == "send_report"

    prev = parse_intent_rules("preview it", context="review")
    assert prev.intent == "preview_report"
