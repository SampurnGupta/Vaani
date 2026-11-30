"""Demo LLM provider (deterministic fallback until Phase 5/7)."""

from __future__ import annotations

from typing import Any


class DemoLLMProvider:
    """Demo-mode LLM provider returning safe empty/deterministic responses."""

    mode: str = "demo"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        return {"status": "demo", "note": "Pre-computed sample data used in demo mode."}

    async def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        return "Summary of recorded visits, not a diagnosis. (Demo mode)"
