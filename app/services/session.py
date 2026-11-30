"""OTP hashing and 30-minute session verification helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Header, HTTPException

from app.db import db_session
from app.services.phone import normalize_indian_phone

OTP_TTL_MINUTES = 5
OTP_MAX_ATTEMPTS = 5
SESSION_TTL_MINUTES = 30


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def generate_otp_code() -> str:
    """Return a cryptographically random 6-digit OTP string."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(challenge_id: str, code: str) -> str:
    """Hash an OTP code bound to its challenge ID (never store plaintext OTP)."""
    return hashlib.sha256(f"{challenge_id}:{code.strip()}".encode("utf-8")).hexdigest()


def verify_otp_hash(challenge_id: str, code: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_otp(challenge_id, code), expected_hash)


def generate_session_token() -> str:
    """Return a random 128+ bit URL-safe session token."""
    return secrets.token_urlsafe(24)


def extract_bearer_token(
    authorization: str | None = Header(default=None),
    x_session_token: str | None = Header(default=None),
) -> str | None:
    if x_session_token:
        return x_session_token.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def require_patient_session(phone: str, token: str | None) -> dict[str, Any]:
    """Validate that token is active and authorized for the given patient phone."""
    if not token:
        raise HTTPException(status_code=401, detail="OTP session required")

    parsed = normalize_indian_phone(phone)
    if not parsed.valid or not parsed.normalized:
        raise HTTPException(status_code=422, detail=parsed.reason or "Invalid phone number")

    with db_session() as conn:
        row = conn.execute(
            "SELECT token, phone, expires_at FROM sessions WHERE token = ?",
            (token,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or unknown session")

    expires_at = datetime.fromisoformat(str(row["expires_at"]))
    if expires_at <= utc_now():
        raise HTTPException(status_code=401, detail="Session expired; please verify OTP again")

    if str(row["phone"]) != parsed.normalized:
        raise HTTPException(status_code=403, detail="Session is not authorized for this patient")

    return {"token": str(row["token"]), "phone": str(row["phone"]), "expires_at": str(row["expires_at"])}


def create_session_for_phone(phone: str) -> tuple[str, str]:
    """Create and persist a 30-minute session for a verified phone."""
    token = generate_session_token()
    expires_at = (utc_now() + timedelta(minutes=SESSION_TTL_MINUTES)).isoformat()
    with db_session() as conn:
        conn.execute(
            "INSERT INTO sessions (token, phone, expires_at) VALUES (?, ?, ?)",
            (token, phone, expires_at),
        )
    return token, expires_at
