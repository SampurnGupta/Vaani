"""Demo messaging provider (generates wa.me link and on-screen preview only)."""

from __future__ import annotations


class DemoMessagingProvider:
    """Demo-mode messaging provider."""

    mode: str = "demo"

    async def send_whatsapp(self, to_phone: str, body: str) -> dict[str, str]:
        return {"channel": "demo_preview", "status": "preview_ready"}
