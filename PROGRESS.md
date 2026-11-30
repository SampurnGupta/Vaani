# PROGRESS

## Current phase: 3: Voice input layer (complete) -> Next: Phase 4

## Task log
- [x] Gate 2 UI enhancements : evidence: added subtle glassmorphism (`backdrop-filter: blur(12px)`), universal homepage (`app/static/home.html`) with Doctor & Patient pain points, dummy Doctor Login/Sign up modal, and Wispr-Flow-style voice-to-text transition into `/console`; tagged `gate-2` (`79b3d35`).
- [x] 3.1 Browser mic capture : evidence: `app/static/js/mic.js` (`MediaRecorder` + `AnalyserNode` level metering, mic-blocked fallback).
- [x] 3.2 Sarvam STT provider spike + adapter : evidence: `docs/stt-notes.md`, `app/providers/stt/live.py` (`saaras:v4`, `mode="codemix"`, in-memory `io.BytesIO` only — zero audio persisted to disk), `app/routes/stt.py` (`POST /api/stt/chunk`).
- [x] 3.3 Demo STT progressive playback : evidence: `data/demo_transcripts/{en_fever,hi_acidity}.json`, `GET /api/stt/sample`, progressive UI playback in `app/static/js/app.js`.
- [x] 3.4 Spoken phone field wiring : evidence: `POST /api/phone/parse` single source of truth via `services/phone.py`, 120ms digit drop-in in `app/static/js/app.js`.
- [x] 3.5 Quota/error fallback : evidence: `test_stt_chunk_provider_error_returns_friendly_fallback` (401/429) returns `fallback_available: true` + UI "Use sample consultation" banner; `.\.venv\Scripts\pytest.exe -q` -> `46 passed`.

## Decisions
- 2026-11-30 Added `python-multipart>=0.0.12` to `requirements.txt` for FastAPI `UploadFile`/`Form` on `POST /api/stt/chunk`.
- 2026-11-30 User-requested UI exception: added subtle glassmorphism on `.card` and a voice-to-text flowing transition from `/` to `/console` while preserving `--bg: #FBFAF7` and `--accent: #0F9D7A`.
- 2026-11-30 Enabled Tamil, Telugu, and Bengali in `app/config.py` when Sarvam live STT is active (per `docs/stt-notes.md`).

## Blockers / questions for the user
- Still need your preferred LLM provider/model (e.g. Gemini, Groq, OpenAI, or Sarvam Chat) before Phase 5/7.

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
