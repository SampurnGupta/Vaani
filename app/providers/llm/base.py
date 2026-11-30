"""LLM provider interface."""

from __future__ import annotations

from typing import Any, Protocol


class LLMProvider(Protocol):
    """Interface for structured extraction, summary, and translation."""

    mode: str

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Return parsed JSON from a prompt."""
        ...

    async def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        """Return plain text from a prompt."""
        ...
