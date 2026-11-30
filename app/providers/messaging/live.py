"""Live messaging provider stub (Twilio WhatsApp sandbox in Phase 8)."""

from __future__ import annotations


class LiveMessagingProvider:
    """Placeholder for Twilio WhatsApp sandbox adapter."""

    mode: str = "live"

    async def send_whatsapp(self, to_phone: str, body: str) -> dict[str, str]:
        raise NotImplementedError("Live Twilio messaging provider is not configured yet.")
