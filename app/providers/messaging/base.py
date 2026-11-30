"""Messaging provider interface (WhatsApp delivery)."""

from __future__ import annotations

from typing import Protocol


class MessagingProvider(Protocol):
    """Interface for sending report links to patients."""

    mode: str

    async def send_whatsapp(self, to_phone: str, body: str) -> dict[str, str]:
        """Send a WhatsApp message and return delivery status."""
        ...
