# PROGRESS

## Current phase: 8: Report, Listen, delivery (complete) -> Next: Phase 9

## Task log
- [x] Gate 0-7 : evidence: `58 passed`, `gate-0` through `gate-7` tagged.
- [x] 8.1-8.4 Public `/r/{token}` report page, translation, Listen TTS, print CSS : evidence: `app/routes/report.py`, `app/services/report.py`, `app/prompts/translate_report.md`, `app/static/report.html`, `app/static/js/report.js`, `@media print` in `app/static/css/base.css`.
- [x] 8.5-8.6 WhatsApp `wa.me` + Twilio sandbox adapter + Sent panel : evidence: `app/providers/messaging/live.py`, `POST /api/visits/{id}/send` in `app/routes/visits.py`, Sent panel in `app/static/index.html` and `app/static/js/app.js`.
- [x] Gate 8 checks : evidence: `.\.venv\Scripts\pytest.exe -q` -> `61 passed` (public `/r/{token}` without login, translation preserves drug names/numbers, full E2E Demo flow).

## Decisions
- 2026-11-30 Twilio WhatsApp sandbox adapter implemented with `httpx` (no extra SDK dependency); not verified against a live Twilio sandbox (marked in Known limitations).

## Blockers / questions for the user
- None. Proceeding to Phase 9 & Phase 10.

## Ideas (not built)
- Production speaker diarization via Sarvam AI batch STT (`with_diarization=True`).

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox adapter is implemented but not live-verified without Twilio credentials.
- Report links are secret-URL based without patient login or expiry in the prototype.
- Speaker diarization in Live mode uses LLM labelling + manual click-to-flip override to conserve free-tier STT credits.
