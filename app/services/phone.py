"""Indian mobile number normalization, validation, and spoken-digit parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_WORD_TO_DIGIT: dict[str, str] = {
    # English
    "zero": "0",
    "oh": "0",
    "o": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    # Hindi (Roman)
    "shunya": "0",
    "sunya": "0",
    "sifar": "0",
    "ek": "1",
    "do": "2",
    "teen": "3",
    "char": "4",
    "chaar": "4",
    "panch": "5",
    "paanch": "5",
    "chhe": "6",
    "che": "6",
    "chhah": "6",
    "saat": "7",
    "sat": "7",
    "aath": "8",
    "ath": "8",
    "nau": "9",
    # Hindi (Devanagari)
    "शून्य": "0",
    "एक": "1",
    "दो": "2",
    "तीन": "3",
    "चार": "4",
    "पांच": "5",
    "पाँच": "5",
    "छह": "6",
    "छे": "6",
    "सात": "7",
    "आठ": "8",
    "नौ": "9",
}

_MULTIPLIERS: dict[str, int] = {
    "double": 2,
    "triple": 3,
}

_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")


@dataclass(frozen=True)
class PhoneParseResult:
    """Result of parsing/normalizing a typed or spoken phone number."""

    raw_digits: str
    normalized: str | None
    valid: bool
    reason: str | None = None


def extract_spoken_digits(text: str) -> str:
    """Convert spoken English/Hindi digit words, multipliers, and numerals into a digit string."""
    if not text:
        return ""

    cleaned = text.translate(_DEVANAGARI_DIGITS)
    # Tokenize words and standalone digit runs while ignoring punctuation
    tokens = re.findall(r"[^\s,;.\-()+]+", cleaned.lower())
    out: list[str] = []
    pending_repeat = 1

    for tok in tokens:
        if tok in _MULTIPLIERS:
            pending_repeat = _MULTIPLIERS[tok]
            continue

        if tok in _WORD_TO_DIGIT:
            out.append(_WORD_TO_DIGIT[tok] * pending_repeat)
            pending_repeat = 1
            continue

        # Pass through digits (e.g., "98765", "+91", "98-76")
        digits_only = re.sub(r"\D", "", tok)
        if digits_only:
            if pending_repeat > 1 and len(digits_only) == 1:
                out.append(digits_only * pending_repeat)
            else:
                out.append(digits_only)
            pending_repeat = 1
        else:
            # Non-digit filler word resets any dangling multiplier
            pending_repeat = 1

    return "".join(out)


def normalize_indian_phone(raw: str) -> PhoneParseResult:
    """Normalize a typed or spoken Indian mobile number to +91XXXXXXXXXX."""
    digits = extract_spoken_digits(raw)
    if not digits:
        return PhoneParseResult(
            raw_digits="",
            normalized=None,
            valid=False,
            reason="No digits found",
        )

    candidate = digits
    if len(candidate) == 12 and candidate.startswith("91"):
        candidate = candidate[2:]
    elif len(candidate) == 11 and candidate.startswith("0"):
        candidate = candidate[1:]

    if len(candidate) != 10:
        return PhoneParseResult(
            raw_digits=digits,
            normalized=None,
            valid=False,
            reason=f"Expected 10 digits, got {len(candidate)}",
        )

    if not _INDIAN_MOBILE_RE.match(candidate):
        return PhoneParseResult(
            raw_digits=digits,
            normalized=None,
            valid=False,
            reason="Indian mobile numbers must start with 6, 7, 8, or 9",
        )

    return PhoneParseResult(
        raw_digits=digits,
        normalized=f"+91{candidate}",
        valid=True,
        reason=None,
    )
