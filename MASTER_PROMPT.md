# MASTER PROMPT: paste this into your coding agent first

Before pasting, fill the three bracketed items in "Facts I am giving you". Put AGENTS.md, CONTEXT.md, DESIGN.md and PLAN.md in the repo root first, and paste the provider documentation (STT and LLM) into the chat or into /docs-provider/.

---

You are the lead engineer on a hackathon prototype. The working title is **Vaani** (rename freely). It is a **voice-first consultation memory for small clinics in India**. Your job is to build one core flow that works end to end, reliably and beautifully, not a full product.

## Read these files first, in this order
1. `AGENTS.md` : how you must work (rules, stack, definition of done).
2. `CONTEXT.md` : what we are building, the flows, data model, API contract, hackathon rules.
3. `DESIGN.md` : the UI system. Quality of the UI is a judged outcome, so follow it.
4. `PLAN.md` : phases and tasks, each with checks and a gate.

Then create `PROGRESS.md` (format is in AGENTS.md) and start Phase 0.

## The product in one paragraph
A doctor in a small clinic with no EMR opens Vaani on a laptop or phone. By voice, they say the patient's name and phone number (the phone number is the patient ID; the number also appears in a field on screen and can be typed instead). The patient proves access with an OTP (in the prototype the OTP is shown on a simulated "patient phone" panel). If the patient has visited before, the doctor immediately sees a **pre-visit brief**: a "story so far" summary, ongoing medicines, the follow-up due, and a visit timeline with the patient's exact past words. The doctor then runs the consultation normally while Vaani records and transcribes it live, labelled Doctor/Patient. When the doctor says "end visit", Vaani extracts a structured report (symptoms with exact quotes, medicines with dose and timing, precautions, next visit). The doctor reviews and approves it; every field is traceable to the transcript line it came from. The patient receives the report on WhatsApp (link + preview), can open it inline on a public report page, and can press **Listen** to have it read aloud in their language. Vaani never prescribes or advises. It only records, structures, and remembers what the doctor said.

## Non-negotiables (the hackathon will reject us otherwise)
- The repo is public, with a `docker-compose.yml`, and **`docker compose up` shows the real main screen on a single port with no keys and no `.env` file**.
- Missing keys never crash the app. The app falls back to **Demo mode** (sample consultations, demo OTP, demo messaging) and shows a clear "key not set" message wherever a live feature needs a key.
- `.env.example` with placeholder values only. Never commit a secret. Never hardcode a key.
- We write our own code (well over 300 lines). No template with tweaks.
- The UI must work when the judge has no WhatsApp, no microphone permission, or an unusual browser or VM: every flow has a non-voice path and a Demo mode path. All assets are self-hosted (no CDN dependencies).
- Safety: the product never prescribes, diagnoses or suggests medicines. The doctor must approve before anything is sent. Use synthetic data only.

## Facts I am giving you (fill before pasting)
- STT provider: **[Wispr Flow API / other: ____ ]**. I will paste its docs. **Do not guess endpoints, message formats, or language support. Read the docs. If something is unclear, tell me and propose a fallback.**
- LLM provider and model: **[____ ]**. I will paste docs or an example call.
- Hosting target for the optional live link: **[Render / Railway / Fly / other: ____ ]**
- Stack default is Python 3.12 + FastAPI + SQLite + vanilla JS (no bundler). Tell me **before Phase 0** if you strongly prefer another stack; otherwise use it.
- Languages: English and Hindi must work end to end. Tamil, Telugu and Bengali are enabled only if the STT provider documentation confirms support (the UI language list is driven by config).

## How you must work
- Work **phase by phase** from `PLAN.md`. Do not start a phase until the previous phase's **gate** passes. Run the checks, paste the evidence (commands and outputs) into `PROGRESS.md`, commit, then report to me in 5 lines or fewer: what was done, what passed, what is risky, what you need from me, what is next.
- If a task is blocked (provider docs unclear, quota error, ambiguity), stop and ask. Do not invent an API shape.
- Prefer boring, small, readable code. No speculative abstractions beyond the provider interfaces described in `CONTEXT.md`.
- Do not add features that are not in `PLAN.md`. Suggestions go in `PROGRESS.md` under "Ideas (not built)".

**Start now with Phase 0 of `PLAN.md`.**
