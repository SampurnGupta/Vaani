# CONTEXT.md: product, flows, contracts

## 1. Hackathon constraints (hard requirements)
- Brief: a working **voice-first** prototype for India; one core flow end to end; theme **Healthcare access**.
- Submission: public GitHub repo, YouTube demo (3 min max), PDF pitch deck (text is read, not images), optional live link.
- Repo must: be public; include `docker-compose.yml`; expose the app on a port showing the **real main screen**; **start without any secret keys** (show "key not set" where needed); include `.env.example` with placeholders; start without a `.env`; contain well over 300 lines of our own code.
- The deck (written separately by the user) covers: problem and solution, users and market, dependencies (voice tools, models, APIs) with cost/availability risk, launch plan. The README must expose the same dependency table.

## 2. Problem
Small clinics in India mostly run without an EMR. Consequences:
1. Patients cannot describe symptoms precisely; doctors miss context.
2. Patients forget what the doctor said (which medicine, when, before/after food, for how long, what to avoid).
3. On a revisit the doctor cannot recall the previous visit or the patient's exact words; patients say "give me the same medicine as last time".
4. Paper prescriptions get lost; handwriting causes dispensing errors.
5. Many patients cannot comfortably read or write, or read a different language than the doctor writes.

## 3. Users
- **Doctor / clinic** (GP, small clinic): hands and eyes must stay on the patient. Voice is the interface.
- **Patient**: needs a clear take-home record in their own language, readable or listenable, on WhatsApp.
- (Later) family caregivers, pharmacists.

## 4. Positioning (use in README and UI copy)
"A voice-first consultation memory for clinics with no EMR: the doctor talks, the patient leaves with a clear record, and the next visit starts with full context." It is not a prescribing tool.

## 5. Core flow (this is the prototype)
```
[Start]  doctor says/types patient name + phone  ->  phone field fills live, doctor can edit
   |
[Verify] OTP is "sent" to patient; shown on simulated patient-phone panel; doctor enters it by voice or keys
   |        (new patient: OTP also records consent and creates the profile)
   |
[Brief]  if returning patient: pre-visit brief (story so far, ongoing medicines, follow-up due, timeline with exact past quotes)
   |        if new patient: "New patient, profile created"
   |
[Consult] continuous recording, live transcript, Doctor/Patient labels
   |        end by button, Space key, or saying "end visit"
   |
[Review] structured report draft; each field links to its source transcript line; flags for needs_review;
   |        diff vs previous visit (medicines added / stopped / changed); doctor edits and approves
   |
[Deliver] report page /r/<token> (inline), schedule strip, Listen (TTS), Print/Save as PDF,
          WhatsApp: wa.me link + on-screen preview (+ Twilio sandbox when configured)
```
History can also be opened any time by voice: "history for 98xxxxxxxx" (OTP required).

## 6. Modes and graceful degradation
| Capability | Live mode (keys present) | Demo mode (no keys / forced / quota error) |
|---|---|---|
| STT | provider adapter (streaming, or chunked REST if no streaming) | plays a bundled sample consultation, transcript appears progressively like live |
| Speaker labels | provider diarization if available, else LLM labelling, else manual toggle | pre-labelled in sample |
| LLM extraction / summary / translation | provider adapter | pre-computed JSON for sample transcripts; deterministic summary builder |
| OTP | `OTP_MODE=demo` always in this prototype: 6-digit code shown on the simulated patient phone | same |
| Messaging | Twilio WhatsApp sandbox adapter | wa.me link + on-screen preview only |
| TTS | browser `speechSynthesis` (keyless) with locale voices | same; if no voice for the language, show a clear message |
If a live call fails (quota, network), the UI shows a friendly message and offers "Use sample consultation" so the demo never dead-ends.

## 7. Extraction schema (pydantic; JSON only, validated, one repair retry)
```json
{
  "language": "hi-IN",
  "symptoms": [
    {"text": "fever for 3 days", "patient_quote": "mujhe teen din se bukhar hai", "duration": "3 days", "source_segment_ids": [4], "needs_review": false}
  ],
  "diagnosis_stated": "viral fever",
  "medicines": [
    {"name": "Paracetamol", "strength": "500 mg", "dose": "1 tablet",
     "schedule": {"morning": true, "afternoon": false, "night": true},
     "food": "after",           // before | after | with | any | null
     "frequency_text": "twice a day",
     "duration_days": 3,
     "extra_instructions": null,
     "source_segment_ids": [9, 10], "needs_review": false, "name_matched_in_list": true}
  ],
  "precautions": [{"text": "Drink plenty of warm water", "source_segment_ids": [12]}],
  "tests_advised": [],
  "follow_up": {"when_text": "after 5 days", "date": null, "source_segment_ids": [14]}
}
```
Rules: only what the doctor said; unknown means `null`; ambiguity means `needs_review: true`; keep patient quotes verbatim in the original language; keep drug names in Latin script.

## 8. Prompts (store in `app/prompts/`, versioned)
1. `label_speakers.md`: assign Doctor/Patient to transcript segments. Output list of ids and roles. No content changes.
2. `extract_visit.md`: transcript segments to extraction schema. Rules from section 7. Never add medicines, doses or advice.
3. `story_so_far.md`: from stored structured visits, write a 5 to 8 line neutral summary. Every statement cites a visit date. No diagnosis speculation, no advice. Label "Summary of recorded visits, not a diagnosis."
4. `translate_report.md`: translate instruction text (precautions, extra instructions, follow-up wording) to the patient language. Keep drug names, strengths, numbers and dates unchanged. Do not add or drop items.
5. `intent.md` (fallback only): classify an utterance into one intent from the list below.

## 9. Voice commands (rules first, LLM only as fallback; English and Hindi phrases)
Intents: `new_visit`, `lookup_history(phone)`, `start_consultation`, `end_consultation`, `approve_report`, `send_report`, `read_aloud`, `go_back`, `cancel`, `set_language(lang)`.
- During the consultation the capture is continuous; only `end_consultation` is recognised then (phrase at the end of an utterance: "end visit", "consultation khatam", plus button and Space).
- Each recognised command lights a command chip in the UI.

## 10. Phone number handling
- Stored form: `+91XXXXXXXXXX`. Accept 10 digits, or with `+91`, `91`, `0` prefix. Indian mobile numbers start with 6 to 9.
- Spoken parsing: English digit words, "double"/"triple", "oh"/"zero", Hindi digit words (Roman and Devanagari), and numerals returned by the provider. Tamil/Telugu/Bengali digit words are best-effort; if the provider returns numerals, that is enough.
- The screen field fills digit by digit while speaking; the doctor can always type or correct. Always show the parsed number for confirmation before sending OTP.

## 11. Data model (SQLite)
- `clinics(id, name)`: single seeded clinic and doctor ("Dr. Demo").
- `patients(id, phone UNIQUE, name, preferred_language, consent_at, created_at)`
- `otp_challenges(id, phone, code_hash, expires_at, attempts, verified_at)`
- `sessions(token, phone, expires_at)`
- `visits(id, patient_id, started_at, ended_at, transcript_json, structured_json, approved_at, report_token UNIQUE, report_language)`
- `brief_cache(patient_id, visit_count, summary_text, created_at)`
Transcript segment: `{id, speaker: doctor|patient|unknown, text, lang, t_start, t_end}`.

## 12. API contract (suggested; deviate only with a note in PROGRESS.md)
- `GET /api/health`, `GET /api/config` (modes, languages, feature flags)
- `POST /api/patients/lookup {phone}` returns `{exists, name?}` only (no history)
- `POST /api/otp/request {phone}` returns `{challenge_id, demo_code}` (demo_code only in demo OTP mode)
- `POST /api/otp/verify {challenge_id, code, name?, consent?}` returns `{session_token, expires_at, is_new}`
- `GET /api/patients/{phone}/brief` (session required) returns `{patient, summary, ongoing_medicines, follow_up_due, timeline[]}`
- `POST /api/visits {phone}` (session) returns `{visit_id}`
- STT: `WS /ws/stt?lang=` (events: `partial`, `final`, `error`) or `POST /api/stt/chunk` if no streaming
- `POST /api/visits/{id}/transcript {segments}`; `POST /api/visits/{id}/extract` returns draft; `PUT /api/visits/{id}/draft`; `POST /api/visits/{id}/approve`
- `GET /api/visits/{id}/report?lang=` (approved only); `POST /api/visits/{id}/send {channel}` (approved only)
- `GET /r/{token}`: public report page (token is the access control; see limitations)
- `POST /api/intent {text, context}`

## 13. Seed data (synthetic, labelled)
- Patient A: 3 prior visits (e.g. recurring seasonal fever and acidity), ongoing medicines, a follow-up due. Hindi/English mix.
- Patient B: 1 prior visit, Tamil or Telugu preferred language (only if that language is enabled).
- Fake phone numbers, obviously synthetic. Two sample consultations (English, Hinglish) as `data/demo_transcripts/*.json`, each with pre-computed extraction JSON.
- A starter `data/medicines.json` of common Indian generic and brand names, used **only** to flag likely misspellings ("name_matched_in_list"), never for clinical logic. Mark it "starter list, unverified".

## 14. Known limitations (must appear in README "Limitations and production roadmap")
- OTP is simulated. Production: SMS/WhatsApp OTP via a provider.
- WhatsApp via Twilio sandbox in the prototype; production uses the WhatsApp Business Platform with approved templates.
- Report links are secret-URL based; production adds patient verification and expiry.
- Guardrails for production, not built here: per-IP rate limits, recording length cap, provider-side hard spend limit, abuse monitoring.
- Privacy: consent capture, no audio storage, encryption at rest, retention policy, alignment with India's DPDP Act 2023.
- Languages: Hindi and English verified; others depend on the STT provider and on TTS voices installed on the viewer's device.
- Family shared numbers and caregiver access are future scope.
- LLM output can be wrong; mitigated by mandatory doctor review, source-linked fields and `needs_review` flags.
