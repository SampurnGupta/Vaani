"""Demo OTP provider (displays code on simulated patient phone panel)."""

from __future__ import annotations


class DemoOTPProvider:
    """Demo-mode OTP provider."""

    mode: str = "demo"

    async def send_otp(self, phone: str, code: str) -> dict[str, str]:
        return {"channel": "demo_panel", "status": "delivered"}
