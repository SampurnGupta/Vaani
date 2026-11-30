# PROGRESS

## Current phase: 5: Pre-visit brief (complete) -> Next: Phase 6

## Task log
- [x] Gate 0-4 : evidence: `49 passed`, `gate-0` through `gate-4` tagged.
- [x] 5.1-5.2 services/brief.py + story_so_far.md + Groq LLM adapter + brief_cache : evidence: `app/services/brief.py`, `app/prompts/story_so_far.md`, `app/providers/llm/live.py` (`https://api.groq.com/openai/v1/chat/completions`, `llama-3.3-70b-versatile`), `app/config.py` (`GROQ_API_KEY` support).
- [x] 5.3-5.4 Brief UI + History tab : evidence: pre-visit brief skeleton/render + expandable timeline with verbatim Devanagari/English quotes in `app/static/index.html` and `app/static/js/app.js`.
- [x] Gate 5 checks : evidence: `.\.venv\Scripts\pytest.exe -q` -> `52 passed` (date-cited deterministic story, cached brief <2s, verbatim Devanagari quote, zero cross-patient leakage).

## Decisions
- 2026-11-30 User specified **Groq** as the LLM provider (`GROQ_API_KEY`, default `llama-3.3-70b-versatile`) using `httpx` (no extra SDK dependency needed).

## Blockers / questions for the user
- None. Ready for Phase 6.

## Ideas (not built)

## Known limitations (feeds README)
- OTP is simulated (`OTP_MODE=demo`).
- WhatsApp delivery uses `wa.me` link + preview in Demo mode; Twilio sandbox when configured.
- Report links are secret-URL based without patient login or expiry in the prototype.
