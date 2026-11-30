"""Live LLM provider backed by Groq (OpenAI-compatible Chat Completions API)."""

from __future__ import annotations

import json
from typing import Any

import httpx

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class LLMProviderError(Exception):
    """Structured error from the LLM provider."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class LiveLLMProvider:
    """Groq LLM adapter using httpx."""

    mode: str = "live"

    def __init__(self, api_key: str, model: str = "openai/gpt-oss-20b") -> None:
        self._api_key = api_key
        self._model = model or "openai/gpt-oss-20b"

    async def _chat(
        self, system_prompt: str, user_prompt: str, json_mode: bool = False
    ) -> str:
        if not self._api_key:
            raise LLMProviderError(401, "LLM API key is not configured.")

        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(GROQ_CHAT_URL, headers=headers, json=payload)
            if resp.status_code == 404 and self._model != "openai/gpt-oss-20b":
                payload["model"] = "openai/gpt-oss-20b"
                resp = await client.post(GROQ_CHAT_URL, headers=headers, json=payload)

        if resp.status_code >= 400:
            raise LLMProviderError(resp.status_code, f"LLM provider error ({resp.status_code})")

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise LLMProviderError(502, "LLM returned no choices.")
        return str(choices[0]["message"]["content"]).strip()

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        raw = await self._chat(system_prompt, user_prompt, json_mode=True)
        return json.loads(raw)

    async def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        return await self._chat(system_prompt, user_prompt, json_mode=False)
