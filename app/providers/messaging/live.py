"""Live messaging provider backed by Twilio WhatsApp Sandbox."""

from __future__ import annotations

import httpx


class LiveMessagingProvider:
    """Twilio WhatsApp sandbox adapter (used only when TWILIO_* env vars are set)."""

    mode: str = "live"

    def __init__(self, account_sid: str, auth_token: str, whatsapp_from: str) -> None:
        self._sid = account_sid
        self._token = auth_token
        self._from = whatsapp_from

    async def send_whatsapp(self, to_phone: str, body: str) -> dict[str, str]:
        if not (self._sid and self._token and self._from):
            raise RuntimeError("Twilio WhatsApp credentials are not configured.")

        url = f"https://api.twilio.com/2010-04-01/Accounts/{self._sid}/Messages.json"
        to_addr = to_phone if to_phone.startswith("whatsapp:") else f"whatsapp:{to_phone}"
        from_addr = self._from if self._from.startswith("whatsapp:") else f"whatsapp:{self._from}"

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                url,
                auth=(self._sid, self._token),
                data={"From": from_addr, "To": to_addr, "Body": body},
            )

        if resp.status_code >= 400:
            return {"channel": "twilio_whatsapp", "status": f"error_{resp.status_code}"}
        data = resp.json()
        return {"channel": "twilio_whatsapp", "status": str(data.get("status", "queued"))}
