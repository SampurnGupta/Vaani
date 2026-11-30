"""Patient lookup endpoint (never returns visit history without OTP session)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import db_session, get_patient_by_phone
from app.services.phone import normalize_indian_phone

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
