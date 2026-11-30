# PROGRESS

## Current phase: 1: Data layer, seed, phone logic (complete) -> Next: Phase 2

## Task log
- [x] 0.1-0.6 Phase 0 + Gate 0 Docker verification : evidence: `docker compose up --build -d` -> `/api/health` returned `{"status":"ok","service":"vaani","modes":{"stt":"demo","llm":"demo","otp":"demo","messaging":"demo"}}`; `/` returned `Demo mode` badge.
- [x] Sarvam STT setup : evidence: `sarvamai-0.1.50` installed and added to `requirements.txt`; `.env` created with `SARVAM_API_KEY=dummy` (gitignored); `scripts/sarvam_stt_smoke.py` reached `api.sarvam.ai` (`saaras:v4`) and returned HTTP 403 `invalid_api_key_error` for dummy key.
- [x] 1.1 schema.sql and db.py : evidence: `app/schema.sql`, `app/db.py` implementing clinics, patients, otp_challenges, sessions, visits, brief_cache.
- [x] 1.2 services/phone.py : evidence: `app/services/phone.py` normalizing +91 numbers and parsing English/Hindi Roman/Devanagari/double/triple spoken digits (`29` parametrized cases in `tests/test_phase1.py` passed).
- [x] 1.3 seed.py : evidence: `app/seed.py` (idempotent; runs on app startup if DB empty; `test_seed_is_idempotent` passed).
- [x] 1.4 medicines.json + services/medicine_check.py : evidence: `data/medicines.json` ("starter list, unverified") and `app/services/medicine_check.py` (`test_medicine_check_flags_and_suggestions` passed).
- [x] 1.5 POST /api/patients/lookup : evidence: `app/routes/patients.py` returning `{exists, normalized_phone, name}` only (`test_patient_lookup_returns_name_only_no_history` passed; `37 passed` in `.\.venv\Scripts\pytest.exe -q`).

## Decisions
- 2026-11-30 Stack: Python 3.12 (Docker) + FastAPI + uvicorn + pydantic v2 + httpx + stdlib sqlite3 + vanilla ES modules (no bundler). Confirmed per AGENTS.md and PLAN.md.
- 2026-11-30 Added `pyproject.toml` with `pythonpath = ["."]` so `pytest -q` resolves `app.*` imports cleanly.
- 2026-11-30 Added `sarvamai>=0.1.0` to `requirements.txt` for Sarvam AI STT (`saaras:v4`), chosen by user.

## Blockers / questions for the user
- None for Phase 2. Still need user's choice of LLM provider/model before Phase 5/7 (or we can use Sarvam/OpenAI/Gemini depending on user's key).

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
