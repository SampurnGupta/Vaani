# PROGRESS

## Current phase: 2: Design system and static UI states (awaiting Gate 2 user review of /ui)

## Task log
- [x] 0.1-0.6 Phase 0 + Gate 0 Docker verification : evidence: `docker compose up --build -d` -> `/api/health` + `/` verified.
- [x] Sarvam STT live check : evidence: `scripts/sarvam_stt_smoke.py` with updated `.env` key returned `request_id='20261130_3b3eb732-b42e-4d82-b359-494fb8b68fed'` (`saaras:v4`).
- [x] 1.1-1.5 Phase 1 + Gate 1 : evidence: `37 passed`, fresh Docker container auto-seeded + `/api/patients/lookup` verified.
- [x] 2.1 tokens.css, base.css, self-hosted fonts, SVG sprite : evidence: `app/static/css/{tokens,base,components}.css`, 6 `.woff2` fonts in `app/static/fonts/`, `app/static/icons/sprite.svg`.
- [x] 2.2-2.3 Signature components + `/ui` gallery : evidence: `app/static/ui.html` served at `/ui`, `test_ui_gallery_serves_all_components` passed.
- [x] 2.4 4-state app shell + History tab : evidence: `app/static/index.html`, `app/static/js/app.js`; `.\.venv\Scripts\pytest.exe -q` -> `41 passed`, zero third-party URLs in static assets.

## Decisions
- 2026-11-30 Stack: Python 3.12 (Docker) + FastAPI + uvicorn + pydantic v2 + httpx + stdlib sqlite3 + vanilla ES modules (no bundler).
- 2026-11-30 Self-hosted `Inter`, `Newsreader`, and `Noto Sans Devanagari` `.woff2` files in `app/static/fonts/` with `unicode-range` for Devanagari so there are zero third-party browser requests.

## Blockers / questions for the user
- Gate 2: Please review `/ui` (and `/` at 1366x768 & 390x844) and confirm approval to proceed to Phase 3.
- Still need your preferred LLM provider/model before Phase 5/7.

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
