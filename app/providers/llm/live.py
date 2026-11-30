"""Live LLM provider stub (implemented in Phase 5/7)."""

from __future__ import annotations

from typing import Any


class LiveLLMProvider:
    """Placeholder for the live LLM adapter."""

    mode: str = "live"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        raise NotImplementedError("Live LLM provider is not configured yet.")

    async def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError("Live LLM provider is not configured yet.")
