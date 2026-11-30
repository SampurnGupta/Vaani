"""OTP provider interface."""

from __future__ import annotations

from typing import Protocol


class OTPProvider(Protocol):
    """Interface for sending OTP codes to patients."""

    mode: str

    async def send_otp(self, phone: str, code: str) -> dict[str, str]:
        """Deliver an OTP code and return delivery metadata."""
        ...
