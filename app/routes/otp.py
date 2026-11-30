"""OTP request and verification endpoints (demo panel in prototype; never logs OTP)."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import load_settings
from app.db import db_session, get_patient_by_phone
from app.providers.otp.demo import DemoOTPProvider
from app.services.phone import normalize_indian_phone
from app.services.session import (
    OTP_MAX_ATTEMPTS,
    OTP_TTL_MINUTES,
    create_session_for_phone,
    generate_otp_code,
    hash_otp,
    utc_now,
    verify_otp_hash,
)

router = APIRouter(prefix="/api/otp", tags=["otp"])


class OTPRequestPayload(BaseModel):
    phone: str


class OTPRequestResponse(BaseModel):
    challenge_id: str
    normalized_phone: str
    expires_in_seconds: int
    demo_code: str | None = None


class OTPVerifyPayload(BaseModel):
    challenge_id: str
    code: str
    name: str | None = None
    consent: bool = False
    preferred_language: str = "en-IN"


class OTPVerifyResponse(BaseModel):
    session_token: str
    expires_at: str
    is_new: bool
    patient: dict[str, Any]


@router.post("/request", response_model=OTPRequestResponse)
async def request_otp(payload: OTPRequestPayload) -> OTPRequestResponse:
    """Issue a 6-digit OTP challenge with 5-minute expiry."""
    parsed = normalize_indian_phone(payload.phone)
    if not parsed.valid or not parsed.normalized:
        raise HTTPException(status_code=422, detail=parsed.reason or "Invalid Indian mobile number")

    challenge_id = secrets.token_urlsafe(12)
    code = generate_otp_code()
    expires_at = (utc_now() + timedelta(minutes=OTP_TTL_MINUTES)).isoformat()

    with db_session() as conn:
        conn.execute(
            "INSERT INTO otp_challenges (id, phone, code_hash, expires_at, attempts, verified_at) "
            "VALUES (?, ?, ?, ?, 0, NULL)",
            (challenge_id, parsed.normalized, hash_otp(challenge_id, code), expires_at),
        )

    settings = load_settings()
    demo_code: str | None = None
    if settings.modes.otp == "demo":
        await DemoOTPProvider().send_otp(parsed.normalized, code)
        demo_code = code

    return OTPRequestResponse(
        challenge_id=challenge_id,
        normalized_phone=parsed.normalized,
        expires_in_seconds=OTP_TTL_MINUTES * 60,
        demo_code=demo_code,
    )


@router.post("/verify", response_model=OTPVerifyResponse)
def verify_otp(payload: OTPVerifyPayload) -> OTPVerifyResponse:
    """Verify OTP code, capture new-patient consent if needed, and issue 30-min session."""
    with db_session() as conn:
        challenge = conn.execute(
            "SELECT id, phone, code_hash, expires_at, attempts, verified_at "
            "FROM otp_challenges WHERE id = ?",
            (payload.challenge_id,),
        ).fetchone()

        if challenge is None:
            raise HTTPException(status_code=404, detail="OTP challenge not found")
        if challenge["verified_at"] is not None:
            raise HTTPException(status_code=400, detail="OTP challenge already used")
        if int(challenge["attempts"]) >= OTP_MAX_ATTEMPTS:
            raise HTTPException(status_code=429, detail="Too many failed attempts; request a new OTP")

        expires_at = datetime.fromisoformat(str(challenge["expires_at"]))
        if expires_at <= utc_now():
            raise HTTPException(status_code=400, detail="OTP expired; request a new code")

        if not verify_otp_hash(payload.challenge_id, payload.code, str(challenge["code_hash"])):
            new_attempts = int(challenge["attempts"]) + 1
            conn.execute(
                "UPDATE otp_challenges SET attempts = ? WHERE id = ?",
                (new_attempts, payload.challenge_id),
            )
            conn.commit()
            if new_attempts >= OTP_MAX_ATTEMPTS:
                raise HTTPException(status_code=429, detail="Too many failed attempts; request a new OTP")
            raise HTTPException(
                status_code=400,
                detail=f"Incorrect OTP. {OTP_MAX_ATTEMPTS - new_attempts} attempts remaining.",
            )

        now_iso = utc_now().isoformat()
        conn.execute(
            "UPDATE otp_challenges SET verified_at = ? WHERE id = ?",
            (now_iso, payload.challenge_id),
        )

        phone = str(challenge["phone"])
        existing = get_patient_by_phone(conn, phone)
        if existing is not None:
            is_new = False
            patient_dict = existing
        else:
            clean_name = (payload.name or "").strip()
            if not clean_name:
                raise HTTPException(status_code=422, detail="Patient name is required for new patients")
            if not payload.consent:
                raise HTTPException(status_code=422, detail="Patient consent is required to create a profile")
            cur = conn.execute(
                "INSERT INTO patients (phone, name, preferred_language, consent_at, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (phone, clean_name, payload.preferred_language or "en-IN", now_iso, now_iso),
            )
            is_new = True
            patient_dict = {
                "id": int(cur.lastrowid),
                "phone": phone,
                "name": clean_name,
                "preferred_language": payload.preferred_language or "en-IN",
                "consent_at": now_iso,
                "created_at": now_iso,
            }

    token, sess_expires = create_session_for_phone(str(patient_dict["phone"]))
    return OTPVerifyResponse(
        session_token=token,
        expires_at=sess_expires,
        is_new=is_new,
        patient=patient_dict,
    )
