# PROGRESS

## Current phase: 7: Extraction and doctor review (complete) -> Next: Phase 8

## Task log
- [x] Gate 0-6 : evidence: `54 passed`, `gate-0` through `gate-6` tagged.
- [x] 7.1-7.2 Extraction schema + prompt + repair retry + post-processing : evidence: `app/prompts/extract_visit.md`, `app/services/extraction.py` (`VisitExtraction`, Groq 1-retry repair, `medicine_check`, `needs_review`).
- [x] 7.3 services/diff.py : evidence: `app/services/diff.py` (`added`, `stopped`, `changed`, `unchanged`).
- [x] 7.4-7.5 Review UI + extract/draft/approve/409 routes : evidence: `app/routes/visits.py`, Review UI with source-line hover highlight + `Mark checked` + Approve gate in `app/static/index.html` and `app/static/js/app.js`.
- [x] Gate 7 checks : evidence: `.\.venv\Scripts\pytest.exe -q` -> `58 passed` (5 transcript fixtures, repair retry, diff, 409 pre-approval guard).

## Decisions
- 2026-11-30 Used `asyncio.run` inside sync pytest functions in `tests/test_phase7.py` to avoid adding `pytest-asyncio` dependency.

## Blockers / questions for the user
- None. Proceeding to Phase 8.

## Ideas (not built)
- Production speaker diarization via Sarvam AI batch STT (`with_diarization=True`).

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
- Speaker diarization in Live mode uses LLM labelling + manual click-to-flip override to conserve free-tier STT credits.
