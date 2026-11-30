"""Application configuration and provider mode computation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

from dotenv import load_dotenv

load_dotenv()

Mode = Literal["live", "demo"]

DEFAULT_LANGUAGES = [
    {"code": "en-IN", "label": "English"},
    {"code": "hi-IN", "label": "हिन्दी (Hindi)"},
]

SARVAM_EXTRA_LANGUAGES = [
    {"code": "ta-IN", "label": "தமிழ் (Tamil)"},
    {"code": "te-IN", "label": "తెలుగు (Telugu)"},
    {"code": "bn-IN", "label": "বাংলা (Bengali)"},
]


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class ProviderModes:
    """Active mode ('live' or 'demo') for each external capability."""

    stt: Mode
    llm: Mode
    otp: Mode
    messaging: Mode

    @property
    def any_live(self) -> bool:
        return any(m == "live" for m in (self.stt, self.llm, self.otp, self.messaging))

    def as_dict(self) -> dict[str, Mode]:
        return {
            "stt": self.stt,
            "llm": self.llm,
            "otp": self.otp,
            "messaging": self.messaging,
        }


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables with safe defaults."""

    port: int
    app_base_url: str
    demo_mode_forced: bool
    stt_provider: str
    stt_api_key: str
    llm_provider: str
    llm_api_key: str
    llm_model: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_from: str
    otp_mode: str
    database_path: str
    modes: ProviderModes
    languages: list[dict[str, str]]


def load_settings() -> Settings:
    """Load settings from current environment variables."""
    demo_forced = _env_bool("DEMO_MODE", False)
    stt_provider = os.getenv("STT_PROVIDER", "").strip().lower()
    sarvam_key = os.getenv("SARVAM_API_KEY", "").strip()
    stt_api_key = os.getenv("STT_API_KEY", "").strip() or sarvam_key
    if stt_api_key and not stt_provider and sarvam_key:
        stt_provider = "sarvam"

    llm_provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    llm_api_key = os.getenv("LLM_API_KEY", "").strip() or groq_key
    if llm_api_key and not llm_provider and groq_key:
        llm_provider = "groq"
    llm_model = os.getenv("LLM_MODEL", "").strip() or "llama-3.3-70b-versatile"
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    twilio_from = os.getenv("TWILIO_WHATSAPP_FROM", "").strip()
    otp_mode = os.getenv("OTP_MODE", "demo").strip().lower() or "demo"

    if demo_forced:
        modes = ProviderModes(stt="demo", llm="demo", otp="demo", messaging="demo")
    else:
        stt_mode: Mode = "live" if stt_api_key else "demo"
        llm_mode: Mode = "live" if llm_api_key else "demo"
        otp_m: Mode = "demo" if otp_mode == "demo" else "demo"
        msg_mode: Mode = (
            "live" if (twilio_sid and twilio_token and twilio_from) else "demo"
        )
        modes = ProviderModes(stt=stt_mode, llm=llm_mode, otp=otp_m, messaging=msg_mode)

    languages = list(DEFAULT_LANGUAGES)
    if modes.stt == "live" and stt_provider in ("sarvam", ""):
        languages.extend(SARVAM_EXTRA_LANGUAGES)

    port_raw = os.getenv("PORT", "3000").strip() or "3000"
    return Settings(
        port=int(port_raw),
        app_base_url=os.getenv("APP_BASE_URL", "http://localhost:3000").rstrip("/"),
        demo_mode_forced=demo_forced,
        stt_provider=stt_provider or "sarvam",
        stt_api_key=stt_api_key,
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=llm_model,
        twilio_account_sid=twilio_sid,
        twilio_auth_token=twilio_token,
        twilio_whatsapp_from=twilio_from,
        otp_mode=otp_mode,
        database_path=os.getenv("DATABASE_PATH", "./data/vaani.db"),
        modes=modes,
        languages=languages,
    )
