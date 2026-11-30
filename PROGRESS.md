# PROGRESS

## Current phase: 10: Hardening and submission pack (COMPLETE — gate-10)

## Task log
- [x] Gate 0-8 : evidence: `61 passed`, `gate-0` through `gate-8` tagged.
- [x] 9.1-9.5 Voice intent parser & polish : evidence: `app/services/intent.py`, `app/prompts/intent.md`, `app/routes/intent.py`, command chips + Esc/Space keyboard shortcuts in `app/static/js/app.js`; `86 passed` (24 intent test cases); tagged `gate-9`.
- [x] 10.1 README.md : evidence: architecture Mermaid diagram, provider dependency table, Demo vs Live table, env vars, deployment notes, limitations & roadmap.
- [x] 10.2 Docker no-key boot : evidence: `docker compose up --build -d` -> `/api/health` all `demo`, `/` shows `Demo mode`, `/r/demo-seed-aarav-v3` serves public report.
- [x] 10.3-10.4 Secrets audit & own-code count : evidence: secrets grep clean (0 matches); `5,626` authored code lines across `app/` + `tests/`; `.\.venv\Scripts\pytest.exe -q` -> `86 passed`.
- [x] 10.6-10.7 Demo script & deck notes : evidence: `docs/demo-script.md` and `docs/deck-notes.md`.

## Decisions
- 2026-11-30 Stack: Python 3.12 (Docker) + FastAPI + uvicorn + pydantic v2 + httpx + stdlib sqlite3 + vanilla ES modules.
- 2026-11-30 STT: Sarvam AI (`saaras:v4`, `mode="codemix"`). LLM: Groq (`llama-3.3-70b-versatile`). TTS: Browser `speechSynthesis`.

## Blockers / questions for the user
- None. All gates `gate-0` through `gate-10` passed.

## Ideas (not built)
- Production speaker diarization via Sarvam AI batch STT (`with_diarization=True`).

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox adapter is implemented but not live-verified without Twilio credentials.
- Report links are secret-URL based without patient login or expiry in the prototype.
- Speaker diarization in Live mode uses LLM labelling + manual click-to-flip override to conserve free-tier STT credits.
