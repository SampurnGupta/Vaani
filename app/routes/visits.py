"""Visit lifecycle routes: create visit and save/label consultation transcript."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.config import load_settings
from app.db import db_session, get_patient_by_phone
from app.providers.llm.live import LiveLLMProvider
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
