# PROGRESS

## Current phase: 4: Visit start, OTP, consent (complete) -> Next: Phase 5

## Task log
- [x] Gate 0-3 : evidence: `46 passed`, `gate-0` through `gate-3` tagged.
- [x] 4.1-4.3 Start screen, OTP request/verify, consent capture : evidence: `app/services/session.py`, `app/routes/otp.py`, Start -> Lookup -> OTP -> Consent wired in `app/static/index.html` and `app/static/js/app.js`.
- [x] 4.4 Session middleware + guarded brief endpoint : evidence: `require_patient_session` in `app/services/session.py`, `GET /api/patients/{phone}/brief` in `app/routes/patients.py`.
- [x] Gate 4 checks : evidence: `.\.venv\Scripts\pytest.exe -q` -> `49 passed` (401 without session, 403 cross-phone, 401 expired session, 5-attempt OTP lock, new-patient consent_at, no duplicate returning patient); zero OTP logging in `app/`.

## Decisions
- 2026-11-30 User specified **Groq** as the LLM provider (do not use Sarvam for LLM) for Phase 5/7.
- 2026-11-30 Added `python-multipart>=0.0.12` to `requirements.txt` for FastAPI `UploadFile`/`Form`.
- 2026-11-30 User-requested UI exception: subtle glassmorphism on `.card` and voice-to-text flowing transition from `/` to `/console`.

## Blockers / questions for the user
- Optional: provide `GROQ_API_KEY` (or `LLM_API_KEY`) and `LLM_MODEL` (e.g. `llama-3.3-70b-versatile`) in `.env` when ready to test Live LLM in Phase 5/7; Demo mode works without keys.

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
