"""Patient report translation (preserving drug names/numbers) and WhatsApp message builder."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

from app.config import load_settings
from app.providers.llm.live import LiveLLMProvider

TRANSLATE_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "translate_report.md"

_DEMO_HI_PHRASES: dict[str, str] = {
    "Drink plenty of warm water and rest": "खूब गुनगुना पानी पिएं और आराम करें।",
    "Avoid spicy and oily food": "तीखा और तला हुआ खाना न खाएं।",
    "Stay hydrated and take adequate rest": "पर्याप्त पानी पिएं और पूरा आराम करें।",
    "after 5 days if fever continues": "यदि बुखार बना रहे तो 5 दिन बाद दिखाएं",
    "after 5 days": "5 दिन बाद दिखाएं",
    "Take only if fever rises": "केवल बुखार बढ़ने पर लें",
    "Take when fever rises": "बुखार बढ़ने पर लें",
}


async def translate_report_data(report: dict[str, Any], target_lang: str) -> dict[str, Any]:
    """Translate instruction text while keeping medicine names, strengths, and numbers untouched."""
    out = copy.deepcopy(report)
    if not target_lang or target_lang.startswith("en"):
        return out

    settings = load_settings()
    if settings.modes.llm == "live":
        try:
            prompt = TRANSLATE_PROMPT_PATH.read_text(encoding="utf-8")
            llm = LiveLLMProvider(api_key=settings.llm_api_key, model=settings.llm_model)
            translated = await llm.complete_json(
                prompt,
                f"Target language: {target_lang}\nReport JSON:\n{json.dumps(out, ensure_ascii=False)}",
            )
            # Safety guard: preserve exact medicine names, strengths, doses, and numbers from original
            orig_meds = out.get("medicines", [])
            trans_meds = translated.get("medicines", [])
            if len(orig_meds) == len(trans_meds):
                for orig_m, tr_m in zip(orig_meds, trans_meds):
                    orig_m["extra_instructions"] = tr_m.get(
                        "extra_instructions", orig_m.get("extra_instructions")
                    )
            if isinstance(translated.get("precautions"), list) and len(translated["precautions"]) == len(
                out.get("precautions", [])
            ):
                out["precautions"] = translated["precautions"]
            if isinstance(translated.get("follow_up"), dict) and isinstance(out.get("follow_up"), dict):
                out["follow_up"]["when_text"] = translated["follow_up"].get(
                    "when_text", out["follow_up"].get("when_text")
                )
            return out
        except Exception:
            pass

    # Deterministic Hindi demo translation
    if target_lang.startswith("hi"):
        for p in out.get("precautions", []):
            txt = str(p.get("text") or "")
            if txt in _DEMO_HI_PHRASES:
                p["text"] = _DEMO_HI_PHRASES[txt]
        for m in out.get("medicines", []):
            extra = m.get("extra_instructions")
            if extra and extra in _DEMO_HI_PHRASES:
                m["extra_instructions"] = _DEMO_HI_PHRASES[extra]
        fu = out.get("follow_up")
        if isinstance(fu, dict) and fu.get("when_text") in _DEMO_HI_PHRASES:
            fu["when_text"] = _DEMO_HI_PHRASES[fu["when_text"]]

    return out


def build_whatsapp_message(patient_name: str, doctor_name: str, report_url: str) -> str:
    """Build a concise patient-friendly WhatsApp message with the report link."""
    return (
        f"Namaste {patient_name}, your visit summary from {doctor_name} is ready.\n"
        f"View or listen to your medicine schedule: {report_url}"
    )


def build_wa_me_url(phone: str, message: str) -> str:
    """Build a wa.me deep link for the given Indian phone and message."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    return f"https://wa.me/{digits}?text={quote(message)}"
