"""Structured visit extraction schema, Groq LLM extraction with 1 repair retry, and post-processing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.config import load_settings
from app.providers.llm.live import LiveLLMProvider
from app.services.medicine_check import check_medicine_name

EXTRACT_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "extract_visit.md"
SAMPLES_DIR = Path(__file__).resolve().parents[2] / "data" / "demo_transcripts"


class MedicineSchedule(BaseModel):
    morning: bool = False
    afternoon: bool = False
    night: bool = False


class SymptomItem(BaseModel):
    text: str
    patient_quote: str | None = None
    duration: str | None = None
    source_segment_ids: list[int] = Field(default_factory=list)
    needs_review: bool = False


class MedicineItem(BaseModel):
    name: str
    strength: str | None = None
    dose: str | None = None
    schedule: MedicineSchedule = Field(default_factory=MedicineSchedule)
    food: Literal["before", "after", "with", "any"] | None = None
    frequency_text: str | None = None
    duration_days: int | None = None
    extra_instructions: str | None = None
    source_segment_ids: list[int] = Field(default_factory=list)
    needs_review: bool = False
    name_matched_in_list: bool = False


class PrecautionItem(BaseModel):
    text: str
    source_segment_ids: list[int] = Field(default_factory=list)


class FollowUpItem(BaseModel):
    when_text: str | None = None
    date: str | None = None
    source_segment_ids: list[int] = Field(default_factory=list)


class VisitExtraction(BaseModel):
    language: str = "en-IN"
    symptoms: list[SymptomItem] = Field(default_factory=list)
    diagnosis_stated: str | None = None
    medicines: list[MedicineItem] = Field(default_factory=list)
    precautions: list[PrecautionItem] = Field(default_factory=list)
    tests_advised: list[str] = Field(default_factory=list)
    follow_up: FollowUpItem | None = None


def post_process_extraction(
    extraction: VisitExtraction, valid_segment_ids: set[int]
) -> VisitExtraction:
    """Validate source_segment_ids, run medicine_check, and derive needs_review flags."""
    for sym in extraction.symptoms:
        sym.source_segment_ids = [sid for sid in sym.source_segment_ids if sid in valid_segment_ids]
        if not sym.source_segment_ids:
            sym.needs_review = True

    for med in extraction.medicines:
        med.source_segment_ids = [sid for sid in med.source_segment_ids if sid in valid_segment_ids]
        matched, _ = check_medicine_name(med.name)
        med.name_matched_in_list = matched
        has_schedule = med.schedule.morning or med.schedule.afternoon or med.schedule.night
        if not matched or (not med.dose and not med.frequency_text and not has_schedule):
            med.needs_review = True
        if med.duration_days is None and not med.extra_instructions:
            med.needs_review = True

    return extraction


def _match_demo_extraction(segments: list[dict[str, Any]], lang: str) -> dict[str, Any] | None:
    texts = {str(s.get("text", "")).strip() for s in segments}
    for fname in ("en_fever.json", "hi_acidity.json"):
        path = SAMPLES_DIR / fname
        if not path.exists():
            continue
        sample = json.loads(path.read_text(encoding="utf-8"))
        sample_texts = {str(s.get("text", "")).strip() for s in sample.get("segments", [])}
        if texts and sample_texts and len(texts & sample_texts) >= 2:
            return dict(sample["extraction"])
    return None


def _deterministic_fallback(segments: list[dict[str, Any]], lang: str) -> dict[str, Any]:
    """Conservative fallback that quotes patient lines without inventing medicines."""
    symptoms = []
    for s in segments:
        if s.get("speaker") == "patient" and s.get("text"):
            symptoms.append(
                {
                    "text": str(s["text"]),
                    "patient_quote": str(s["text"]),
                    "duration": None,
                    "source_segment_ids": [int(s["id"])],
                    "needs_review": True,
                }
            )
    return {
        "language": lang or "en-IN",
        "symptoms": symptoms,
        "diagnosis_stated": None,
        "medicines": [],
        "precautions": [],
        "tests_advised": [],
        "follow_up": None,
    }


async def extract_visit_data(
    segments: list[dict[str, Any]], lang: str = "en-IN"
) -> VisitExtraction:
    """Extract structured visit data using Groq LLM (with 1 repair retry) or Demo fallback."""
    valid_ids = {int(s["id"]) for s in segments if "id" in s}

    # Check bundled demo sample match first in Demo mode
    settings = load_settings()
    if settings.modes.llm == "demo":
        matched = _match_demo_extraction(segments, lang)
        raw = matched if matched is not None else _deterministic_fallback(segments, lang)
        return post_process_extraction(VisitExtraction.model_validate(raw), valid_ids)

    system_prompt = EXTRACT_PROMPT_PATH.read_text(encoding="utf-8")
    user_prompt = f"Language: {lang}\nTranscript segments:\n{json.dumps(segments, ensure_ascii=False)}"
    llm = LiveLLMProvider(api_key=settings.llm_api_key, model=settings.llm_model)

    last_err: Exception | None = None
    for attempt in range(2):
        try:
            prompt_to_send = (
                user_prompt
                if attempt == 0
                else f"{user_prompt}\n\nPrevious JSON failed validation ({last_err}). Return valid JSON only."
            )
            raw_json = await llm.complete_json(system_prompt, prompt_to_send)
            validated = VisitExtraction.model_validate(raw_json)
            return post_process_extraction(validated, valid_ids)
        except (ValidationError, json.JSONDecodeError, Exception) as exc:
            last_err = exc

    # Graceful fallback if LLM fails both attempts
    matched = _match_demo_extraction(segments, lang)
    raw = matched if matched is not None else _deterministic_fallback(segments, lang)
    return post_process_extraction(VisitExtraction.model_validate(raw), valid_ids)
