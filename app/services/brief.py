"""Pre-visit brief assembly, deterministic story builder, and brief_cache."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.config import load_settings
from app.providers.llm.live import LiveLLMProvider

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "story_so_far.md"
DISCLAIMER = "Summary of recorded visits, not a diagnosis."


def _parse_structured(visit: dict[str, Any]) -> dict[str, Any]:
    raw = visit.get("structured_json")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(str(raw))
    except json.JSONDecodeError:
        return {}


def _visit_date(visit: dict[str, Any]) -> str:
    return str(visit.get("started_at") or "")[:10]


def extract_ongoing_medicines(
    visits: list[dict[str, Any]], now: datetime | None = None
) -> list[dict[str, Any]]:
    """Return medicines from the latest approved visit that are not past their duration."""
    ref_now = now or datetime.now(timezone.utc)
    approved = [v for v in visits if v.get("approved_at")]
    if not approved:
        return []

    latest = approved[0]
    started_raw = str(latest.get("started_at") or "")
    try:
        started_dt = datetime.fromisoformat(started_raw)
        if started_dt.tzinfo is None:
            started_dt = started_dt.replace(tzinfo=timezone.utc)
    except ValueError:
        started_dt = ref_now

    structured = _parse_structured(latest)
    ongoing: list[dict[str, Any]] = []
    for med in structured.get("medicines", []):
        days = med.get("duration_days")
        if days is None:
            ongoing.append(med)
            continue
        try:
            end_dt = started_dt + timedelta(days=int(days))
            if end_dt >= ref_now:
                ongoing.append(med)
        except (TypeError, ValueError):
            ongoing.append(med)
    return ongoing


def extract_follow_up_due(visits: list[dict[str, Any]]) -> str | None:
    """Return the follow-up due text or date from the latest approved visit."""
    approved = [v for v in visits if v.get("approved_at")]
    if not approved:
        return None
    fu = _parse_structured(approved[0]).get("follow_up") or {}
    return fu.get("date") or fu.get("when_text")


def build_timeline(visits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build visit timeline items preserving verbatim patient quotes."""
    items: list[dict[str, Any]] = []
    for v in visits:
        s = _parse_structured(v)
        items.append(
            {
                "visit_id": v["id"],
                "date": _visit_date(v),
                "approved": bool(v.get("approved_at")),
                "diagnosis_stated": s.get("diagnosis_stated"),
                "symptoms": s.get("symptoms", []),
                "medicines": s.get("medicines", []),
                "follow_up": s.get("follow_up"),
            }
        )
    return items


def build_deterministic_story(patient_name: str, visits: list[dict[str, Any]]) -> str:
    """Build a neutral, date-cited summary without calling an LLM."""
    if not visits:
        return "New patient, profile created. No prior visits recorded."

    lines: list[str] = []
    for v in visits[:6]:
        date_str = _visit_date(v)
        s = _parse_structured(v)
        syms = [sym.get("text") for sym in s.get("symptoms", []) if sym.get("text")]
        meds = [
            f"{m.get('name')} {m.get('strength') or ''}".strip()
            for m in s.get("medicines", [])
            if m.get("name")
        ]
        sym_part = ", ".join(syms) if syms else "general consultation"
        med_part = f" Medicines noted: {', '.join(meds)}." if meds else ""
        lines.append(f"[{date_str}] {patient_name} visited for {sym_part}.{med_part}")

    lines.append(DISCLAIMER)
    return "\n".join(lines)


async def get_or_build_brief(
    conn: sqlite3.Connection,
    patient: dict[str, Any],
    visits: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return cached or freshly built pre-visit brief for a single patient."""
    patient_id = int(patient["id"])
    prior_visits = [v for v in visits if v.get("approved_at")]
    visit_count = len(prior_visits)

    if visit_count == 0:
        return {
            "patient": patient,
            "visit_count": 0,
            "summary": "First visit — no previous records.",
            "ongoing_medicines": [],
            "follow_up_due": None,
            "last_visit": None,
            "timeline": [],
            "cached": False,
        }

    cached_row = conn.execute(
        "SELECT visit_count, summary_text FROM brief_cache WHERE patient_id = ?",
        (patient_id,),
    ).fetchone()

    if cached_row is not None and int(cached_row["visit_count"]) == visit_count:
        summary_text = str(cached_row["summary_text"])
        is_cached = True
    else:
        summary_text = build_deterministic_story(str(patient["name"]), prior_visits)
        settings = load_settings()
        if settings.modes.llm == "live":
            try:
                system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
                timeline_payload = json.dumps(build_timeline(prior_visits), ensure_ascii=False)
                llm = LiveLLMProvider(
                    api_key=settings.llm_api_key, model=settings.llm_model
                )
                candidate = await llm.complete_text(
                    system_prompt,
                    f"Patient: {patient['name']}\nVisits:\n{timeline_payload}",
                )
                if candidate:
                    if DISCLAIMER not in candidate:
                        candidate = f"{candidate}\n{DISCLAIMER}"
                    summary_text = candidate
            except Exception:
                # Fall back cleanly to deterministic summary
                pass

        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        conn.execute(
            "INSERT INTO brief_cache (patient_id, visit_count, summary_text, created_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(patient_id) DO UPDATE SET "
            "visit_count = excluded.visit_count, "
            "summary_text = excluded.summary_text, "
            "created_at = excluded.created_at",
            (patient_id, visit_count, summary_text, now_iso),
        )
        is_cached = False

    return {
        "patient": patient,
        "visit_count": visit_count,
        "summary": summary_text,
        "ongoing_medicines": extract_ongoing_medicines(prior_visits),
        "follow_up_due": extract_follow_up_due(prior_visits),
        "last_visit": _visit_date(prior_visits[0]),
        "timeline": build_timeline(prior_visits),
        "cached": is_cached,
    }
