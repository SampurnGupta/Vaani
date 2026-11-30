# AGENTS.md: working agreement for the coding agent

## Mission
Build **Vaani**, a voice-first doctor-patient consultation memory for Indian clinics, as a hackathon prototype. One core flow, end to end, polished. Read `CONTEXT.md`, `DESIGN.md`, `PLAN.md` before coding.

## Stack and commands
- Python 3.12, FastAPI, uvicorn, pydantic v2, httpx, stdlib `sqlite3` (small data layer, no ORM), pytest.
- Frontend: plain HTML + CSS + ES modules. **No bundler, no framework build step, no CDN.** Fonts and icons are self-hosted under `app/static/`.
- One container, one port (default 3000). SQLite file lives in `./data` (mounted volume).
- Commands you must keep working:
  - `docker compose up --build` : starts the app, no `.env` needed
  - `pytest -q` : runs all tests
  - `python -m app.seed` : (re)seeds synthetic data, idempotent

## Repo layout (keep it)
```
docker-compose.yml  Dockerfile  .env.example  README.md
AGENTS.md  CONTEXT.md  DESIGN.md  PLAN.md  PROGRESS.md
app/
  main.py  config.py  db.py  schema.sql  seed.py
  providers/{stt,llm,otp,messaging}/   # base.py + real impl + demo impl each
  services/   # phone.py intent.py extraction.py brief.py report.py diff.py
  routes/
  prompts/    # *.md prompt files, versioned in git
  static/     # index.html, css/, js/, fonts/, icons/
data/         # sqlite volume, medicines.json, demo_transcripts/
tests/
```

## Provider rule (most important architecture rule)
Every external service sits behind a small interface with **two implementations**: a real one (used only when its env vars are present) and a demo one (used otherwise or when forced). `/api/health` reports which is active. The UI reads `/api/config` to show "Demo mode" badges and "key not set" messages. No route or UI code may call a vendor SDK directly.

## Safety rules (apply to code and to prompts)
1. Never generate medical advice, diagnoses, drug suggestions or dosage suggestions. The LLM may only restructure what the doctor said.
2. If a value was not said in the transcript, it is `null`. Never fill gaps. Ambiguous values are flagged `needs_review: true`.
3. Nothing is sent to a patient until the doctor has approved the report (enforced in the API, not only the UI).
4. Patient history endpoints require a verified OTP session (enforced in the API, covered by tests).
5. Do not store audio. Store transcript text only. Do not log transcripts or phone numbers except at DEBUG level behind an env flag.
6. All seeded and sample data is **synthetic** and labelled so. The UI shows a "Prototype: use fake data" notice.
7. Every AI-generated text shown to users carries a short provenance label ("Generated from the recorded visit, approved by Dr. ___").

## Security and secrets
- Secrets only from environment variables. Never print them. Never commit `.env`.
- Before every commit run a secrets grep (`grep -rIn -E "(sk-|AC[0-9a-f]{32}|api[_-]?key\s*=\s*['\"][^'\"]{8,})" .` excluding `.env.example`) and confirm it is clean.
- Report tokens are random 128-bit URL-safe strings. OTP codes expire in 5 minutes. Sessions expire in 30 minutes.

## Code quality
- Type hints on public functions. Pydantic models for every request, response and the extraction schema.
- Pure functions for parsing (phone, intents, diff) with unit tests.
- Errors: never show a stack trace in the UI; show a friendly message and a "Use sample instead" or "Try again" action.
- Keep functions short. Comment *why*, not *what*.
- Add a dependency only if necessary, and record it in `PROGRESS.md` under "Decisions" with a reason.

## Frontend rules
- Follow `DESIGN.md` exactly: tokens in CSS variables, no inline magic colours, no emojis as icons, no gradients except where DESIGN.md allows.
- Every voice action has a keyboard and mouse alternative. Every screen works at 1366x768 and 390x844.
- `aria-live` on the transcript, visible focus rings, `prefers-reduced-motion` respected.
- No network requests to third-party hosts from the browser (verify in DevTools Network tab or by grep).

## Git
- Small commits. Message format: `phase-N: short imperative summary`.
- Commit only when that task's checks pass. Tag each passed gate: `git tag gate-N`.

## PROGRESS.md format (you maintain it)
```
# PROGRESS
## Current phase: N: <name>
## Task log
- [x] N.1 <task> : evidence: <command + short output / file>
- [ ] N.2 ...
## Decisions
- <date> <decision> : <reason>
## Blockers / questions for the user
## Ideas (not built)
## Known limitations (feeds README)
```

## Definition of done (every task)
1. Code written and runs inside Docker.
2. Task checks in `PLAN.md` executed, with evidence recorded.
3. Tests added or updated, `pytest -q` green.
4. No secrets in the diff, `.env.example` updated if env vars changed.
5. `PROGRESS.md` updated, committed.

## Never do
- Invent provider API details. Ask or read the docs.
- Skip a gate, delete a failing test to pass, or mock away the thing a check is meant to verify.
- Build features outside `PLAN.md`, or use real patient data.
- Require a key, account or internet for the app to start.
