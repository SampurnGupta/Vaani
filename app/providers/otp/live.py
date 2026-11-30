"""Live OTP provider stub."""

from __future__ import annotations


class LiveOTPProvider:
    """Placeholder for live SMS/WhatsApp OTP delivery."""

    mode: str = "live"

    async def send_otp(self, phone: str, code: str) -> dict[str, str]:
        raise NotImplementedError("Live OTP provider is not configured.")
