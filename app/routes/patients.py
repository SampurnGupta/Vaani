"""Patient lookup endpoint (never returns visit history without OTP session)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.db import db_session, get_patient_by_phone, get_visits_for_patient
from app.services.phone import normalize_indian_phone
from app.services.session import extract_bearer_token, require_patient_session

router = APIRouter(prefix="/api/patients", tags=["patients"])


class PatientLookupRequest(BaseModel):
    phone: str


class PatientLookupResponse(BaseModel):
    exists: bool
    normalized_phone: str
    name: str | None = None


@router.post("/lookup", response_model=PatientLookupResponse)
def lookup_patient(payload: PatientLookupRequest) -> PatientLookupResponse:
    """Check whether a patient exists by phone; returns name only (no history)."""
    parsed = normalize_indian_phone(payload.phone)
    if not parsed.valid or not parsed.normalized:
        raise HTTPException(status_code=422, detail=parsed.reason or "Invalid Indian mobile number")

    with db_session() as conn:
        patient = get_patient_by_phone(conn, parsed.normalized)

    if patient is None:
        return PatientLookupResponse(exists=False, normalized_phone=parsed.normalized, name=None)

    return PatientLookupResponse(
        exists=True,
        normalized_phone=parsed.normalized,
        name=str(patient["name"]),
    )


@router.get("/{phone}/brief")
def get_patient_brief(
    phone: str,
    token: str | None = Depends(extract_bearer_token),
) -> dict[str, Any]:
    """Return patient pre-visit brief (requires verified OTP session for this phone)."""
    session = require_patient_session(phone, token)
    with db_session() as conn:
        patient = get_patient_by_phone(conn, session["phone"])
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient not found")
        visits = get_visits_for_patient(conn, int(patient["id"]))

    return {
        "patient": patient,
        "visit_count": len(visits),
        "summary": "Summary of recorded visits, not a diagnosis.",
        "ongoing_medicines": [],
        "follow_up_due": None,
        "timeline": [],
    }
