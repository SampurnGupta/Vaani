"""Starter medicine name spelling check (flagging only, never clinical logic)."""

from __future__ import annotations

import json
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path

MEDICINES_PATH = Path(__file__).resolve().parents[2] / "data" / "medicines.json"


@lru_cache(maxsize=1)
def load_medicine_list() -> tuple[str, ...]:
    """Load starter medicine names from data/medicines.json."""
    if not MEDICINES_PATH.exists():
        return ()
    data = json.loads(MEDICINES_PATH.read_text(encoding="utf-8"))
    return tuple(str(name).strip() for name in data.get("medicines", []) if str(name).strip())


def check_medicine_name(name: str | None) -> tuple[bool, str | None]:
    """Return (exact_or_case_insensitive_match, closest_suggestion_if_unmatched)."""
    if not name or not name.strip():
        return False, None

    cleaned = name.strip()
    catalog = load_medicine_list()
    lower_map = {m.lower(): m for m in catalog}
    if cleaned.lower() in lower_map:
        return True, None

    matches = get_close_matches(cleaned.lower(), list(lower_map.keys()), n=1, cutoff=0.75)
    suggestion = lower_map[matches[0]] if matches else None
    return False, suggestion
