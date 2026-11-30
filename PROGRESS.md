# PROGRESS

## Current phase: 6: Consultation capture (complete) -> Next: Phase 7

## Task log
- [x] Gate 0-5 : evidence: `52 passed`, `gate-0` through `gate-5` tagged.
- [x] 6.1-6.4 Consult capture, speaker labelling, transcript persistence : evidence: `app/prompts/label_speakers.md`, `app/routes/visits.py` (`POST /api/visits`, `POST /api/visits/{id}/transcript`), click-to-flip speaker override + jump-to-latest + "end visit" / Space / button stop in `app/static/index.html` and `app/static/js/app.js`.
- [x] Gate 6 checks : evidence: `.\.venv\Scripts\pytest.exe -q` -> `54 passed`.

## Decisions
- 2026-11-30 Sarvam REST `saaras:v4` single-chunk transcription does not provide diarization (Sarvam batch diarization is heavier on free-tier credits). Used Groq LLM speaker labelling (`label_speakers.md`) + manual click-to-flip override for the prototype; noted Sarvam batch diarization for production.

## Blockers / questions for the user
- None. Proceeding to Phase 7.

## Ideas (not built)
- Production speaker diarization via Sarvam AI batch STT (`with_diarization=True`) or dual-mic clinic capture.

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
- Speaker diarization in Live mode uses LLM labelling + manual click-to-flip override to conserve free-tier STT credits.
