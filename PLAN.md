# PLAN.md: phases, tasks, checks, gates

Rules: work in order. A phase's **Gate** must pass (evidence in `PROGRESS.md`, `git tag gate-N`) before the next phase starts. Priority tags: **P0** required for the core flow, **P1** should have, **P2** stretch. If something has to be cut, cut P2, then P1, never P0. Everything is judged by the end-to-end demo in Demo mode first, Live mode second.

---

## Phase 0: Foundations and no-key boot (P0)
**Tasks**
- 0.1 Scaffold repo layout from `AGENTS.md`. `Dockerfile`, `docker-compose.yml` (port 3000, `./data` volume, healthcheck on `/api/health`, no required env).
- 0.2 `config.py`: read env with safe defaults; compute modes (`stt`, `llm`, `otp`, `messaging` each `live|demo`); `DEMO_MODE=1` forces demo.
- 0.3 Provider interfaces (`base.py`) and **demo implementations** for stt, llm, otp, messaging. Real implementations are stubs raising "not configured" until their phase.
- 0.4 `GET /api/health`, `GET /api/config`. `index.html` main screen shell served at `/` (real branded screen, not a default page) with mode badge.
- 0.5 `.env.example` (placeholders only: `PORT`, `APP_BASE_URL`, `DEMO_MODE`, `STT_PROVIDER`, `STT_API_KEY`, `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `OTP_MODE=demo`, `DATABASE_PATH`). README stub with run instructions.
- 0.6 `PROGRESS.md` created. Secrets-grep script in `scripts/check_secrets.sh`.
**Checks**
- From a clean clone with no `.env`: `docker compose up --build` then open `http://localhost:3000` shows the Vaani screen and a "Demo mode" badge.
- `curl localhost:3000/api/health` returns modes all `demo`.
- Setting a fake `STT_API_KEY` flips only `stt` to `live` (unit test on config).
- `pytest -q` green; secrets grep clean.
**Gate 0:** all checks pass; `git tag gate-0`.

## Phase 1: Data layer, seed, phone logic (P0)
**Tasks**
- 1.1 `schema.sql`, `db.py` (connection helper, tiny repositories) per `CONTEXT.md` section 11.
- 1.2 `services/phone.py`: normalize/validate (+91 rules) and **spoken-number parser** (English, Hindi Roman and Devanagari, double/triple, numerals pass-through).
- 1.3 `seed.py`: synthetic clinic, patients A and B, visits with structured JSON; idempotent; runs on container start if DB is empty.
- 1.4 `medicines.json` starter list + `services/medicine_check.py` (fuzzy match flag only).
- 1.5 `POST /api/patients/lookup` (exists, name only).
**Checks**
- Unit tests: at least 25 phone cases (valid, invalid, prefixes, spoken English/Hindi, "double nine", "triple five", mixed numerals) all pass.
- Seeding twice creates no duplicates (test).
- `lookup` for patient A returns `exists: true`, never returns history.
**Gate 1:** tests green; fresh container has seeded data; tag `gate-1`.

## Phase 2: Design system and static UI states (P0)
**Tasks**
- 2.1 `tokens.css`, `base.css`, self-hosted fonts (Latin + Devanagari at minimum), icon set (inline SVG sprite).
- 2.2 Components per `DESIGN.md`: mic orb (all states), phone field (digit drop-in, validate, shake), simulated patient phone, command chips, transcript lines, timeline, report assembly cards, schedule strip, WhatsApp preview, Listen pill, skeletons.
- 2.3 A hidden `/ui` page that renders every component and state with static data (the component gallery).
- 2.4 App shell with the four states (Start, Consult, Review, Sent) and the History tab, navigable with fake data, responsive.
**Checks**
- `/ui` renders all components with no console errors.
- DevTools Network shows **zero** third-party requests; fonts load from our origin.
- Visual checks at 1366x768 and 390x844 (screenshots saved to `docs/screens/` if browser tooling is available, else manual checklist in PROGRESS.md).
- Contrast check for text tokens; keyboard tab order works; reduced-motion verified.
**Gate 2:** I (the user) review `/ui` and approve the look before Phase 3 continues. Tag `gate-2`.

## Phase 3: Voice input layer (P0)
**Tasks**
- 3.1 Browser mic capture module (permission handling, AnalyserNode level for the orb, graceful "mic blocked" state with keyboard alternative).
- 3.2 **Provider spike**: read the STT provider docs I supplied; write `docs/stt-notes.md` (streaming vs REST, audio format, languages, diarization, limits, auth). Implement the real STT adapter behind the interface; if no streaming, use timed chunks with `MediaRecorder`.
- 3.3 Demo STT: plays a bundled sample transcript progressively (timed events identical in shape to live events).
- 3.4 Wire the phone field: spoken digits fill the field live via `services/phone.py` rules (server or client; keep one source of truth).
- 3.5 Quota/failure handling: on error show a friendly message and a "Use sample consultation" action.
**Checks**
- Demo mode: pressing the mic fills the phone field and the transcript pane from the sample with realistic timing.
- Live mode (manual, with key): speak a phone number in English and in Hindi; field fills; wrong digits can be typed over.
- Simulate provider 401/429 (test double): UI shows the friendly message and the sample fallback works.
- No audio is persisted anywhere (grep for file writes of audio; document in PROGRESS.md).
**Gate 3:** tests green; manual live check recorded (or marked "blocked: needs key" with demo path passing); tag `gate-3`.

## Phase 4: Visit start, OTP, consent (P0)
**Tasks**
- 4.1 Start screen: name + phone (voice or typed), parsed number confirmation.
- 4.2 OTP: `POST /api/otp/request`, `verify`; hashed code, 5-minute expiry, 5 attempts; demo code displayed on the simulated patient phone; code can be entered by voice (digits) or keys.
- 4.3 New patient: consent checkbox/phrase captured and stored (`consent_at`), profile created on verify. Returning patient: session issued.
- 4.4 Session middleware: history/visit endpoints require a valid session for that phone.
**Checks**
- API tests: brief endpoint returns 401 without a session; with a session for another phone returns 403; expired session rejected; wrong code increments attempts and locks after 5.
- New-patient flow creates a patient with `consent_at` set; returning flow does not duplicate.
- The OTP code is never logged (grep).
**Gate 4:** tests green; end-to-end click-through of Start to Verified works in Demo mode; tag `gate-4`.

## Phase 5: Pre-visit brief (P0)
**Tasks**
- 5.1 `services/brief.py`: assemble ongoing medicines (from latest approved visit, not past duration), follow-up due, last visit, recurring symptoms (deterministic).
- 5.2 `story_so_far`: LLM summary in Live mode with the prompt rules in `CONTEXT.md`; deterministic template summary in Demo mode or on failure; cached in `brief_cache` keyed by visit count.
- 5.3 Brief UI: story, three facts, timeline with expandable visits and exact patient quotes; skeleton while loading; empty state for new patients ("New patient, profile created").
- 5.4 History tab and voice command `history for <phone>` (goes through OTP).
**Checks**
- Seeded patient A shows brief in under 2s after verify (cached path); every sentence of the summary maps to a visit date (test on the deterministic builder; manual check on the LLM one).
- Patient quotes render verbatim in original script; Devanagari renders correctly.
- Brief endpoint output contains no data from other patients (test).
**Gate 5:** tests green; screenshots or manual checklist; tag `gate-5`.

## Phase 6: Consultation capture (P0)
**Tasks**
- 6.1 Consult screen: continuous capture, live transcript, command chip "End visit", Space and button to stop, `aria-live` transcript, "jump to latest".
- 6.2 Speaker labelling: provider diarization if available; otherwise run `label_speakers.md` through the LLM after each chunk batch or at the end; **manual override** (click a line to flip speaker). Demo samples are pre-labelled.
- 6.3 Save segments to the visit on stop; handle accidental refresh by saving progress every N seconds (P1).
- 6.4 Language selector (only enabled languages), passed to STT.
**Checks**
- Demo mode: run the English and Hinglish sample consultations to the end; transcript saved; stop by button, Space and the phrase "end visit".
- Live mode (manual): a 2-minute two-person conversation produces a labelled transcript; at least manual override works.
- Mic denied path: user can still run the sample consultation and the rest of the flow.
**Gate 6:** tests green; tag `gate-6`.

## Phase 7: Extraction and doctor review (P0, the heart of the product)
**Tasks**
- 7.1 Pydantic models for the extraction schema; `extract_visit.md` prompt; LLM adapter; JSON validation with one repair retry; Demo mode returns the precomputed JSON.
- 7.2 Post-processing: link `source_segment_ids`; run `medicine_check` to set `name_matched_in_list`; derive `needs_review` for unmatched names, missing dose/timing, or low confidence.
- 7.3 `services/diff.py`: compare medicines with the previous approved visit (added/stopped/changed).
- 7.4 Review UI: field-by-field assembly animation, source hover highlight, inline edit, "Changes since last visit" strip, **Approve** button (disabled until all `needs_review` items are acknowledged or edited).
- 7.5 `POST /approve` sets `approved_at` and generates `report_token`.
**Checks**
- Fixture tests with at least 5 transcripts (English, Hinglish, one with ambiguous dose, one with no medicines, one with a misspelled drug): schema valid; **missing facts are null; no invented medicines or doses** (assert on a transcript lacking a duration).
- Diff tests: added, stopped, changed dose, unchanged.
- API test: `send` and `report` endpoints return 409 before approval.
- Manual: hovering a medicine highlights its source line.
**Gate 7:** tests green; tag `gate-7`. This is the minimum viable demo: if time runs out after this phase, Phase 8 P0 items are still required to submit.

## Phase 8: Report, Listen, delivery (P0)
**Tasks**
- 8.1 Public report page `/r/<token>`: patient-friendly layout, schedule strip, precautions, next visit, provenance label, "Approved by Dr. ___ on <date>", language toggle (original and patient language), works at 320px.
- 8.2 `translate_report.md` flow (Live mode); Demo mode ships pre-translated Hindi for the samples. Medicine names/numbers untouched (test: they are identical after translation).
- 8.3 **Listen**: browser `speechSynthesis`, reads schedule, precautions and follow-up in the chosen language; pause/resume; clear message if the voice is missing.
- 8.4 Print stylesheet and "Save as PDF" button (browser print). Server-side PDF is P2 and only if fonts for the scripts can be embedded.
- 8.5 WhatsApp: build the message text and the `wa.me` link with the report URL; on-screen WhatsApp preview; Twilio sandbox adapter used only when env vars exist (P1); delivery result shown in the UI.
- 8.6 "Sent" screen: preview, link, copy button, QR code of the report URL (P1, generated locally, no external service).
**Checks**
- Open the report URL in a fresh private window: full report visible without WhatsApp, without login.
- Listen works in English; Hindi works where a voice exists; otherwise the message is shown.
- Translation test: set of drug names/numbers equal before and after.
- Print preview is one clean column.
- Twilio adapter (if configured): test with the user's own sandbox-joined number; otherwise mark "not verified" in PROGRESS.md.
**Gate 8:** the complete demo path (Start, OTP, Brief, Consult, Review, Approve, Report, Listen, WhatsApp preview) runs in Demo mode without errors; tag `gate-8`.

## Phase 9: Voice command layer and polish (P0/P1)
**Tasks**
- 9.1 `services/intent.py`: rule-based intent matching (English and Hindi phrases) with tests; LLM fallback only in Live mode.
- 9.2 Wire intents to UI actions and light command chips; command-mode capture (push-to-talk with Space or the orb) separate from consultation capture.
- 9.3 Empty/error/loading states everywhere; copy pass; consistent focus management after each state change.
- 9.4 Performance: no layout shift, fonts preloaded, transcript rendering efficient, page weight reasonable.
- 9.5 Accessibility pass: keyboard-only run-through; reduced motion; screen-reader labels.
**Checks**
- At least 20 intent test phrases pass (including Hindi and noisy variants such as "history for nine eight seven...").
- Every step of the core flow can be completed **by voice alone** (checklist) and **by keyboard/mouse alone** (checklist).
- Kill network mid-flow: friendly errors, no dead ends.
**Gate 9:** both checklists complete; tag `gate-9`.

## Phase 10: Hardening and submission pack (P0)
**Tasks**
- 10.1 README: what it is, screenshots/GIF, one-command start, env var table, architecture diagram (text or Mermaid), **provider dependency table** (provider, purpose, cost/availability risk, fallback), Demo vs Live mode, "Limitations and production roadmap" from `CONTEXT.md` section 14, how to run tests.
- 10.2 Fresh-clone test: clone to a new directory, no `.env`, `docker compose up --build`, verify main screen and a complete Demo-mode run.
- 10.3 Secrets audit: grep the repo and git history; `.env` ignored; `.env.example` placeholders only.
- 10.4 Own-code check: count lines of authored code (target well above 300; list in PROGRESS.md).
- 10.5 Deployment notes for the live link: env vars to set, persistent volume or DB, `APP_BASE_URL` so report links are absolute; confirm the deployed app serves the main screen and report page.
- 10.6 Demo support: `docs/demo-script.md` (3-minute storyboard: problem 20s, first visit by voice 70s, revisit with brief 50s, safety and close 30s), and a reset command to re-seed before recording.
- 10.7 Deck input: `docs/deck-notes.md` listing facts the user needs for the PDF (dependencies and risks, users, market-size sources to look up and cite, launch plan, roadmap). Do **not** invent market numbers.
**Checks:** every item above executed with evidence.
**Gate 10 (submission readiness):** public repo opens, fresh clone works with no keys, README complete, demo script ready; tag `gate-10`.

---

## Cut order if time runs short
1. QR code, server-side PDF, autosave (P2)
2. Tamil/Telugu/Bengali, LLM intent fallback, Twilio adapter polish (P1)
3. Report translation in Live mode (keep pre-translated Hindi for samples)
4. Never cut: Demo mode, OTP gate, brief, consult, review with approve, report page, Listen, README, Docker boot, secrets hygiene.

## Per-phase report format (agent to user, 5 lines)
Done / Passed (evidence) / Risks / Needs from user / Next.
