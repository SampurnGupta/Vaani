"""Rule-based voice intent parser (English & Hindi) with optional Live LLM fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.services.phone import extract_spoken_digits, normalize_indian_phone

INTENT_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "intent.md"


@dataclass(frozen=True)
class IntentResult:
    intent: str
    phone: str | None = None
    name: str | None = None
    otp_code: str | None = None
    language: str | None = None
    source: str = "rules"


def _extract_patient_name(raw: str) -> str | None:
    m = re.search(
        r"(?:patient(?:'s)?\s+name\s+is|name\s+is|naam\s+hai|patient\s+is)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)",
        raw,
        re.IGNORECASE,
    )
    if not m:
        return None
    candidate = m.group(1).strip()
    # Stop before number words if any leaked in
    stop_words = {"phone", "number", "mobile", "nine", "eight", "seven", "six", "zero", "one", "two", "three", "four", "five"}
    parts = []
    for w in candidate.split():
        if w.lower() in stop_words:
            break
        parts.append(w)
    return " ".join(parts) if parts else None


def parse_intent_rules(text: str, context: str = "start") -> IntentResult:
    """Pure rule-based intent matcher for English and Hindi clinic commands."""
    raw = (text or "").strip()
    low = raw.lower()
    if not low:
        return IntentResult(intent="unknown")

    # During consultation, only end_consultation is recognised
    if context == "consult":
        if re.search(r"(end visit|stop visit|finish consultation|consultation khatam|visit khatam|consultation is over( now)?|खत्म)", low):
            return IntentResult(intent="end_consultation")
        return IntentResult(intent="unknown")

    # OTP context: 6 spoken digits
    digits = extract_spoken_digits(raw)
    if context == "otp" and len(digits) == 6:
        return IntentResult(intent="otp_code", otp_code=digits)

    # Confirmation intent
    if re.search(r"\b(confirm|yes|haan|proceed|send otp|ok send)\b", low):
        return IntentResult(intent="confirm")

    # History lookup with optional phone (check before generic intake)
    if any(k in low for k in ("history", "purana record", "pichhla", "इतिहास", "पिछला")):
        parsed = normalize_indian_phone(digits) if digits else None
        phone = parsed.normalized if (parsed and parsed.valid) else None
        return IntentResult(intent="lookup_history", phone=phone)

    # Patient intake (name + optional phone)
    extracted_name = _extract_patient_name(raw)
    parsed_phone = normalize_indian_phone(digits) if digits else None
    if extracted_name or (parsed_phone and parsed_phone.valid):
        return IntentResult(
            intent="intake_patient",
            name=extracted_name,
            phone=parsed_phone.normalized if (parsed_phone and parsed_phone.valid) else None,
        )

    if any(k in low for k in ("new visit", "naya visit", "nayi visit", "नया विजिट", "start over")):
        return IntentResult(intent="new_visit")

    if any(k in low for k in ("start consultation", "start visit", "shuru karo", "शुरू")):
        return IntentResult(intent="start_consultation")

    if any(k in low for k in ("end visit", "stop visit", "consultation khatam", "खत्म")):
        return IntentResult(intent="end_consultation")

    if any(k in low for k in ("approve", "manzoor", "confirm report", "मंजूर")):
        return IntentResult(intent="approve_report")

    if any(k in low for k in ("send report", "send whatsapp", "whatsapp it", "whatsapp bhejo", "bhej do", "send it", "भेजो")) or low == "send":
        return IntentResult(intent="send_report")

    if any(k in low for k in ("preview", "preview it", "show report", "open report")):
        return IntentResult(intent="preview_report")

    if any(k in low for k in ("read aloud", "listen", "padh kar sunao", "sunao", "सुनो")):
        return IntentResult(intent="read_aloud")

    if any(k in low for k in ("go home", "home page", "homepage", "back to home", "ghar")):
        return IntentResult(intent="go_home")

    if any(k in low for k in ("open console", "doctor console", "console kholo")):
        return IntentResult(intent="open_console")

    if any(k in low for k in ("go back", "pichhe", "peeche", "वापस")):
        return IntentResult(intent="go_back")

    if any(k in low for k in ("cancel", "band karo", "रद्द")):
        return IntentResult(intent="cancel")

    if any(k in low for k in ("hindi", "हिन्दी", "english", "angrezi", "tamil", "telugu", "bengali")):
        if "hindi" in low or "हिन्दी" in low:
            return IntentResult(intent="set_language", language="hi-IN")
        if "tamil" in low:
            return IntentResult(intent="set_language", language="ta-IN")
        if "telugu" in low:
            return IntentResult(intent="set_language", language="te-IN")
        if "bengali" in low:
            return IntentResult(intent="set_language", language="bn-IN")
        return IntentResult(intent="set_language", language="en-IN")

    return IntentResult(intent="unknown")
