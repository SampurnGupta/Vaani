"""Voice intent classification endpoint (rules first, LLM fallback in Live mode)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import load_settings
from app.providers.llm.live import LiveLLMProvider
from app.services.intent import INTENT_PROMPT_PATH, IntentResult, parse_intent_rules

router = APIRouter(prefix="/api", tags=["intent"])


class IntentRequest(BaseModel):
    text: str
    context: str = "start"


@router.post("/intent")
async def classify_intent(payload: IntentRequest) -> dict[str, Any]:
    """Classify a voice command using deterministic rules, with Live LLM fallback."""
    res = parse_intent_rules(payload.text, context=payload.context)
    if res.intent != "unknown" or payload.context == "consult":
        return asdict(res)

    settings = load_settings()
    if settings.modes.llm == "live":
        try:
            prompt = INTENT_PROMPT_PATH.read_text(encoding="utf-8")
            llm = LiveLLMProvider(api_key=settings.llm_api_key, model=settings.llm_model)
            data = await llm.complete_json(prompt, payload.text)
            return asdict(
                IntentResult(
                    intent=str(data.get("intent", "unknown")),
                    phone=data.get("phone"),
                    language=data.get("language"),
                    source="llm",
                )
            )
        except Exception:
            pass

    return asdict(res)
