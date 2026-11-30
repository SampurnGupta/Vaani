"""Visit lifecycle routes: create visit and save/label consultation transcript."""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.config import load_settings
from app.db import db_session, get_patient_by_phone
from app.providers.llm.live import LiveLLMProvider
from app.providers.messaging.demo import DemoMessagingProvider
from app.providers.messaging.live import LiveMessagingProvider
from app.services.diff import diff_medicines
from app.services.extraction import VisitExtraction, extract_visit_data
from app.services.report import build_wa_me_url, build_whatsapp_message
from app.services.session import extract_bearer_token, require_patient_session, utc_now

router = APIRouter(prefix="/api/visits", tags=["visits"])

LABEL_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "label_speakers.md"


class CreateVisitRequest(BaseModel):
    phone: str
    report_language: str = "en-IN"


class TranscriptSegment(BaseModel):
    id: int
    speaker: str = "unknown"
    text: str
    lang: str = "en-IN"
    t_start: float = 0.0
    t_end: float = 0.0


class SaveTranscriptRequest(BaseModel):
    segments: list[TranscriptSegment]
    ended: bool = True


def _get_visit_and_verify_session(visit_id: int, token: str | None) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute(
            "SELECT v.id, v.patient_id, v.started_at, v.ended_at, v.transcript_json, "
            "v.structured_json, v.approved_at, v.report_token, v.report_language, p.phone "
            "FROM visits v JOIN patients p ON v.patient_id = p.id WHERE v.id = ?",
            (visit_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Visit not found")
    require_patient_session(str(row["phone"]), token)
    return dict(row)


@router.post("")
def create_visit(
    payload: CreateVisitRequest,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Create a new consultation visit for an OTP-verified patient."""
    session = require_patient_session(payload.phone, token)
    now_iso = utc_now().isoformat()
    with db_session() as conn:
        patient = get_patient_by_phone(conn, session["phone"])
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient not found")
        cur = conn.execute(
            "INSERT INTO visits (patient_id, started_at, transcript_json, report_language) "
            "VALUES (?, ?, '[]', ?)",
            (int(patient["id"]), now_iso, payload.report_language or "en-IN"),
        )
        visit_id = int(cur.lastrowid)
    return {"visit_id": visit_id, "patient_id": int(patient["id"]), "started_at": now_iso}


@router.post("/{visit_id}/transcript")
async def save_transcript(
    visit_id: int,
    payload: SaveTranscriptRequest,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Save transcript segments to the visit; label unknown speakers via LLM in Live mode."""
    _get_visit_and_verify_session(visit_id, token)
    segments = [s.model_dump() for s in payload.segments]

    has_unknown = any(s["speaker"] == "unknown" for s in segments)
    settings = load_settings()
    if has_unknown and settings.modes.llm == "live" and segments:
        try:
            prompt = LABEL_PROMPT_PATH.read_text(encoding="utf-8")
            llm = LiveLLMProvider(api_key=settings.llm_api_key, model=settings.llm_model)
            result = await llm.complete_json(prompt, json.dumps(segments, ensure_ascii=False))
            label_map = {
                int(item["id"]): str(item["speaker"])
                for item in result.get("labels", [])
                if item.get("speaker") in ("doctor", "patient")
            }
            for seg in segments:
                if seg["speaker"] == "unknown" and seg["id"] in label_map:
                    seg["speaker"] = label_map[seg["id"]]
        except Exception:
            pass

    ended_at = utc_now().isoformat() if payload.ended else None
    with db_session() as conn:
        conn.execute(
            "UPDATE visits SET transcript_json = ?, ended_at = COALESCE(?, ended_at) WHERE id = ?",
            (json.dumps(segments, ensure_ascii=False), ended_at, visit_id),
        )

    return {"visit_id": visit_id, "segments": segments, "ended_at": ended_at}


def _previous_approved_medicines(patient_id: int, current_visit_id: int) -> list[dict[str, Any]]:
    with db_session() as conn:
        row = conn.execute(
            "SELECT structured_json FROM visits "
            "WHERE patient_id = ? AND id != ? AND approved_at IS NOT NULL "
            "ORDER BY started_at DESC, id DESC LIMIT 1",
            (patient_id, current_visit_id),
        ).fetchone()
    if row is None or not row["structured_json"]:
        return []
    try:
        data = json.loads(str(row["structured_json"]))
        return list(data.get("medicines", []))
    except json.JSONDecodeError:
        return []


@router.post("/{visit_id}/extract")
async def extract_visit(
    visit_id: int,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Extract structured draft from the visit transcript and diff vs previous approved visit."""
    visit = _get_visit_and_verify_session(visit_id, token)
    segments = json.loads(str(visit["transcript_json"] or "[]"))
    draft = await extract_visit_data(segments, lang=str(visit.get("report_language") or "en-IN"))
    draft_dict = draft.model_dump()

    with db_session() as conn:
        conn.execute(
            "UPDATE visits SET structured_json = ? WHERE id = ?",
            (json.dumps(draft_dict, ensure_ascii=False), visit_id),
        )

    prev_meds = _previous_approved_medicines(int(visit["patient_id"]), visit_id)
    diff = diff_medicines(draft_dict.get("medicines", []), prev_meds)
    return {"visit_id": visit_id, "draft": draft_dict, "diff": diff, "segments": segments}


@router.put("/{visit_id}/draft")
def update_draft(
    visit_id: int,
    payload: VisitExtraction,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Save doctor edits to the structured visit draft."""
    visit = _get_visit_and_verify_session(visit_id, token)
    draft_dict = payload.model_dump()
    with db_session() as conn:
        conn.execute(
            "UPDATE visits SET structured_json = ? WHERE id = ?",
            (json.dumps(draft_dict, ensure_ascii=False), visit_id),
        )
    prev_meds = _previous_approved_medicines(int(visit["patient_id"]), visit_id)
    diff = diff_medicines(draft_dict.get("medicines", []), prev_meds)
    return {"visit_id": visit_id, "draft": draft_dict, "diff": diff}


@router.post("/{visit_id}/approve")
def approve_visit(
    visit_id: int,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Doctor-approve the visit draft and generate a 128-bit URL-safe report token."""
    visit = _get_visit_and_verify_session(visit_id, token)
    if not visit.get("structured_json"):
        raise HTTPException(status_code=400, detail="Extract or save a draft before approving")

    draft = VisitExtraction.model_validate(json.loads(str(visit["structured_json"])))
    unresolved = [s.text for s in draft.symptoms if s.needs_review] + [
        m.name for m in draft.medicines if m.needs_review
    ]
    if unresolved:
        raise HTTPException(
            status_code=409,
            detail=f"Resolve needs_review items before approving: {', '.join(unresolved)}",
        )

    approved_at = utc_now().isoformat()
    report_token = visit.get("report_token") or secrets.token_urlsafe(16)
    with db_session() as conn:
        conn.execute(
            "UPDATE visits SET approved_at = ?, report_token = ? WHERE id = ?",
            (approved_at, report_token, visit_id),
        )

    settings = load_settings()
    return {
        "visit_id": visit_id,
        "approved_at": approved_at,
        "report_token": report_token,
        "report_url": f"{settings.app_base_url}/r/{report_token}",
    }


@router.get("/{visit_id}/report")
def get_visit_report(
    visit_id: int,
    lang: str | None = None,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Return approved visit report; 409 before doctor approval."""
    visit = _get_visit_and_verify_session(visit_id, token)
    if not visit.get("approved_at"):
        raise HTTPException(status_code=409, detail="Visit must be approved by the doctor first")
    return {
        "visit_id": visit_id,
        "approved_at": visit["approved_at"],
        "report_token": visit["report_token"],
        "language": lang or visit["report_language"],
        "report": json.loads(str(visit["structured_json"] or "{}")),
    }


class SendReportRequest(BaseModel):
    channel: str = "whatsapp"


@router.post("/{visit_id}/send")
async def send_visit_report(
    visit_id: int,
    payload: SendReportRequest,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Send approved report to patient; 409 before doctor approval."""
    visit = _get_visit_and_verify_session(visit_id, token)
    if not visit.get("approved_at"):
        raise HTTPException(status_code=409, detail="Visit must be approved by the doctor before sending")

    with db_session() as conn:
        patient = get_patient_by_phone(conn, str(visit["phone"]))
    patient_name = str(patient["name"]) if patient else "Patient"
    settings = load_settings()
    report_url = f"{settings.app_base_url}/r/{visit['report_token']}"
    message = build_whatsapp_message(patient_name, "Dr. Demo", report_url)
    wa_me_url = build_wa_me_url(str(visit["phone"]), message)

    if settings.modes.messaging == "live":
        result = await LiveMessagingProvider(
            settings.twilio_account_sid,
            settings.twilio_auth_token,
            settings.twilio_whatsapp_from,
        ).send_whatsapp(str(visit["phone"]), message)
    else:
        result = await DemoMessagingProvider().send_whatsapp(str(visit["phone"]), message)

    return {
        "visit_id": visit_id,
        "channel": payload.channel,
        "report_url": report_url,
        "wa_me_url": wa_me_url,
        "message": message,
        "delivery": result,
    }
