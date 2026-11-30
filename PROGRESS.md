# PROGRESS

## Current phase: 0: Foundations and no-key boot (awaiting Docker daemon check & STT/LLM choice)

## Task log
- [x] 0.1 Scaffold repo layout, Dockerfile, docker-compose.yml : evidence: `Dockerfile`, `docker-compose.yml`, `requirements.txt`, `pyproject.toml`, `app/` and `data/` layout created.
- [x] 0.2 config.py with safe defaults and mode computation : evidence: `app/config.py`; `pytest -q` (`test_default_modes_are_all_demo`, `test_stt_key_flips_only_stt_to_live`, `test_demo_mode_flag_overrides_keys` passed).
- [x] 0.3 Provider interfaces (base.py) and demo implementations + real stubs : evidence: `app/providers/{stt,llm,otp,messaging}/{base,demo,live}.py`.
- [x] 0.4 GET /api/health, GET /api/config, branded index.html shell with mode badge : evidence: `curl -sS http://127.0.0.1:3000/api/health` -> `{"status":"ok","service":"vaani","modes":{"stt":"demo","llm":"demo","otp":"demo","messaging":"demo"}}`; `/` serves Vaani shell with `Demo mode` badge.
- [x] 0.5 .env.example and README.md stub : evidence: `.env.example` (placeholders only) and `README.md`.
- [x] 0.6 scripts/check_secrets.sh and Phase 0 tests : evidence: `.\.venv\Scripts\pytest.exe -q` -> `5 passed`; secrets grep clean (0 matches).

## Decisions
- 2026-11-30 Stack: Python 3.12 (Docker) + FastAPI + uvicorn + pydantic v2 + httpx + stdlib sqlite3 + vanilla ES modules (no bundler). Confirmed per AGENTS.md and PLAN.md.
- 2026-11-30 Added `pyproject.toml` with `pythonpath = ["."]` so `pytest -q` resolves `app.*` imports cleanly.

## Blockers / questions for the user
- Docker Desktop daemon was not running (`//./pipe/dockerDesktopLinuxEngine` not found), so `docker compose up --build` could not be executed in Phase 0; local `uvicorn` + `pytest -q` verified instead.
- Awaiting user confirmation on free/reliable STT, TTS, and LLM providers before Phase 3/7.

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
