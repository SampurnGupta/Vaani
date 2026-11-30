# Vaani — Voice-First Consultation Memory for Clinics

**Live App:** [https://vaani-7fs9.onrender.com/](https://vaani-7fs9.onrender.com/)

**Vaani** is a voice-first clinical memory built for small clinics in India that operate without an EMR. The doctor talks naturally; Vaani listens, structures, remembers, and delivers a clear, listenable care record to the patient—while **the doctor stays in the loop** and **every data access key remains with the patient**.

> Vaani never diagnoses, prescribes, or invents clinical advice. It only records, structures, and remembers what the doctor said, with mandatory doctor approval before anything is shared.

---

## Why Vaani Matters (Impact & Use Cases)

- **For Doctors — Pattern recall & staying in the loop:** Zero mid-visit typing. Returning patients surface a **"Story so far"** brief and visit timeline so doctors immediately spot recurring symptom patterns (e.g., recurring seasonal fever or acidity) and ongoing medicines. **The doctor always stays in the loop**—every field links to its transcript line and requires explicit doctor approval (`409 Conflict` before approval).
- **For Patients — Zero pharmacist errors & full clarity:** Patients remember every medicine, dose, and Morning / Afternoon / Night + before/after-food schedule, eliminating illegible handwriting and **leaving zero scope for the wrong medicine to be dispensed by the pharmacist**. They can **Listen** aloud in their language or save as PDF—while **all history access stays gated behind patient OTP consent**.

---

## Voice-First Product Experience & UI

- **Always-Ready Vaani Companion:** An interactive, lifelike **Vaani** orb mascot (with cursor eye-tracking, breathing aura, and animated speaking wave) greets the doctor on load (*"Hi Doctor, how are you? I'm ready to start with the consultation whenever you are."*) and wakes via `"Vaani"` or `Ctrl+M` across every screen.
- **End-to-End Voice Control:**
  1. **Voice Intake & Confirmation:** Say *"Hi Vaani, the patient's name is Sam 9876543210"* → Vaani fills the number, repeats it aloud, and waits for *"confirm"*.
  2. **Patient-Controlled OTP Gate:** Vaani triggers OTP, accepts spoken 6-digit codes, and unlocks protected history only with the patient's verification and consent.
  3. **Continuous Consultation Capture:** Click or speak once; Vaani records and transcribes continuously via rolling in-memory audio segments until the doctor says *"the consultation is over now"* or *"end visit"*.
  4. **Speaker Diarization & Traceable Review:** Groq LLM labels `Doctor` / `Patient` lines (with instant click-to-flip override), extracts structured fields linked to exact transcript lines, flags uncertain items (`needs_review`), and diffs against the previous approved visit.
  5. **Report Ready Prompt & Delivery:** Vaani announces *"Hi doctor, the report is generated. Should I WhatsApp it or do you want to preview it?"*—then generates, stores, and shares `/r/<token>` via WhatsApp (`wa.me` / Twilio) with **Listen** TTS and **Save as PDF**.
- **Calm, Self-Hosted UI:** Built with warm ivory (`#FBFAF7`), clinical teal (`#0F9D7A`), subtle glassmorphism, self-hosted `Inter`, `Newsreader`, and `Noto Sans Devanagari` fonts, and **zero third-party browser requests**.

---

## Architecture & Provider Stack

```mermaid
flowchart LR
  UI["Vaani Web App (Homepage, Console, Product Tour)"] --> API["FastAPI Backend (Port 3000)"]
  API --> DB["SQLite Consultation & Session Store"]
  API --> STT["Sarvam AI (saaras:v4, codemix) | Sample Fallback"]
  API --> LLM["Groq (openai/gpt-oss-20b) | Deterministic Fallback"]
  API --> MSG["Twilio WhatsApp / wa.me Deep Link"]
  API --> PUB["Patient Report /r/<token> + Browser TTS + Print PDF"]
```

| Provider | Purpose | Cost / Availability Risk | Graceful Fallback |
|---|---|---|---|
| **Sarvam AI (`saaras:v4`)** | Multilingual & Hinglish STT (`codemix`) | Starter credits / rate limits (`429`) | Bundled English & Hinglish sample consultations |
| **Groq (`openai/gpt-oss-20b`)** | Speaker labelling, JSON extraction, brief summary, translation | Free-tier RPM/TPM limits | Deterministic summary builder & pre-computed JSON |
| **Twilio WhatsApp / `wa.me`** | Patient report delivery | Sandbox opt-in / messaging fees | `wa.me` deep link + on-screen WhatsApp preview |
| **Browser `speechSynthesis`** | Vaani assistant voice & patient **Listen** | Device-installed OS/browser voices | Clear inline message when a language voice is missing |

---

## Quick Start & Deployment

### Local (Docker, zero setup)
```bash
docker compose up --build
```
Open [http://localhost:3000](http://localhost:3000) (Homepage), [http://localhost:3000/console](http://localhost:3000/console) (Doctor Console), or [http://localhost:3000/ui](http://localhost:3000/ui) (Interactive Product Tour). Without a `.env` file, Vaani boots seamlessly with sample consultations; with `SARVAM_API_KEY` and `GROQ_API_KEY` in `.env`, Live STT & LLM activate automatically.

### Cloud Deploy (Render Blueprint)
[render.yaml](file:///d:/Vaani/render.yaml) is included at the repository root for one-click HTTPS Docker deployment (HTTPS is required by browsers for live microphone access). Set `SARVAM_API_KEY`, `GROQ_API_KEY`, and `APP_BASE_URL` in Render's environment settings.

### Tests & Verification
```bash
pytest -q
```
- **90 automated tests passing** covering phone/spoken-digit parsing, OTP security & session isolation, pre-visit briefs, speaker labelling, extraction safety (`null` for unstated facts, `409` pre-approval guard), medicine diffing, translation preservation, and 25+ voice intents.

---

## Environment Variables (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `3000` | Server port |
| `APP_BASE_URL` | `http://localhost:3000` | Base URL for `/r/<token>` links |
| `DEMO_MODE` | `0` | Set `1` to force offline sample mode |
| `STT_PROVIDER` / `SARVAM_API_KEY` | `sarvam` / empty | Enables live Sarvam `saaras:v4` STT |
| `LLM_PROVIDER` / `GROQ_API_KEY` / `LLM_MODEL` | `groq` / empty / `openai/gpt-oss-20b` | Enables live Groq diarization, extraction, and summaries |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` | empty | Enables automated Twilio WhatsApp delivery |
| `OTP_MODE` | `demo` | Patient-phone OTP mode |
| `DATABASE_PATH` | `./data/vaani.db` | SQLite database path |

---

## Limitations and Production Roadmap

- **OTP & Patient Identity:** Simulated patient-phone OTP in the current release; production integrates SMS / WhatsApp OTP verification.
- **WhatsApp Business Platform:** Uses `wa.me` deep links and Twilio sandbox today; production uses approved WhatsApp Business API templates.
- **Report Access Controls:** Secret 128-bit URL tokens today; production adds patient OTP/PIN verification and link expiry.
- **Production Guardrails & Privacy:** Per-IP rate limiting, recording duration caps, spend limits, encryption at rest, retention policies, and full DPDP Act 2023 compliance.
- **Diarization & Future STT Readiness:** Live speaker labelling uses Groq LLM + manual click-to-flip to conserve STT credits; Vaani's modular provider architecture is **scalable by design** and ready to plug in **Wispr API** for ultra-low-latency dictation alongside Sarvam batch diarization (`with_diarization=True`) and expanded regional languages.
- **Caregiver & Ecosystem Scale:** Containerized FastAPI + pluggable adapters scale cleanly to cloud Postgres, shared family/caregiver access, and ABDM-compatible health record export.
