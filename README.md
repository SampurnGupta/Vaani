# Vaani

A voice-first consultation memory for clinics with no EMR: the doctor talks, the patient leaves with a clear record, and the next visit starts with full context. **It is not a prescribing tool.**

## One-Command Start (No Keys Required)

```bash
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000) for the homepage, [http://localhost:3000/console](http://localhost:3000/console) for the doctor console, and [http://localhost:3000/ui](http://localhost:3000/ui) for the component gallery. Without API keys or a `.env` file, Vaani boots in **Demo mode** with synthetic data.

## Architecture

```mermaid
flowchart LR
  UI["Doctor Console / Homepage (Vanilla JS)"] --> API["FastAPI (port 3000)"]
  API --> DB["SQLite (./data/vaani.db)"]
  API --> STT["STT Adapter (Sarvam saaras:v4 | Demo)"]
  API --> LLM["LLM Adapter (Groq Llama 3.3 | Demo)"]
  API --> MSG["Messaging Adapter (Twilio Sandbox | wa.me Preview)"]
  API --> PUB["Public Report /r/<token> + Browser TTS"]
```

## Demo Mode vs Live Mode

| Capability | Live mode (keys present) | Demo mode (no keys / `DEMO_MODE=1`) |
|---|---|---|
| Speech-to-Text | Sarvam AI `saaras:v4` (`codemix`, in-memory chunks) | Bundled English & Hinglish sample consultations |
| LLM (Extraction, Summary, Labelling, Translation) | Groq (`llama-3.3-70b-versatile`) | Pre-computed JSON + deterministic builders |
| OTP Verification | Simulated patient-phone panel (`OTP_MODE=demo`) | Same |
| WhatsApp Delivery | Twilio WhatsApp Sandbox | `wa.me` deep link + on-screen preview |
| Text-to-Speech (Listen) | Browser `speechSynthesis` (keyless) | Same |

## Provider Dependency Table

| Provider | Purpose | Cost / Availability Risk | Fallback in Vaani |
|---|---|---|---|
| **Sarvam AI (`saaras:v4`)** | Multilingual & Hinglish STT | Free starter credits; rate limits (`429`) | Automatic fallback to bundled sample consultations |
| **Groq (`llama-3.3-70b-versatile`)** | JSON extraction, brief summary, translation | Free-tier RPM/TPM limits | Deterministic story builder & pre-computed sample JSON |
| **Twilio WhatsApp Sandbox** | Automated WhatsApp delivery | Sandbox opt-in required; paid in prod | `wa.me` link + on-screen WhatsApp preview |
| **Browser `speechSynthesis`** | Patient report Listen (TTS) | Depends on OS/browser installed voices | Clear inline message if language voice is missing |

## Environment Variables (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `3000` | Server port |
| `APP_BASE_URL` | `http://localhost:3000` | Base URL for `/r/<token>` links |
| `DEMO_MODE` | `0` | Set `1` to force Demo mode |
| `STT_PROVIDER` / `SARVAM_API_KEY` | `sarvam` / empty | Enables Live Sarvam STT |
| `LLM_PROVIDER` / `GROQ_API_KEY` / `LLM_MODEL` | `groq` / empty / `llama-3.3-70b-versatile` | Enables Live Groq LLM |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` | empty | Enables Twilio WhatsApp sandbox |
| `OTP_MODE` | `demo` | Simulated OTP panel |
| `DATABASE_PATH` | `./data/vaani.db` | SQLite file path |

## Run Tests & Re-seed

```bash
pytest -q
python -m app.seed
```

## Deployment Notes

For Render / Railway / Fly.io:
1. Mount a persistent volume at `/app/data` (or set `DATABASE_PATH`).
2. Set `APP_BASE_URL` to your public HTTPS URL so generated `/r/<token>` links are absolute.
3. No API keys are required to deploy in Demo mode.

## Limitations and Production Roadmap

- OTP is simulated (`OTP_MODE=demo`). Production: SMS/WhatsApp OTP via a provider.
- WhatsApp via Twilio sandbox in the prototype; production uses the WhatsApp Business Platform with approved templates.
- Report links are secret-URL based; production adds patient verification and expiry.
- Guardrails for production, not built here: per-IP rate limits, recording length cap, provider-side hard spend limit, abuse monitoring.
- Privacy: consent capture, no audio storage, encryption at rest, retention policy, alignment with India's DPDP Act 2023.
- Languages: Hindi and English verified; others depend on the STT provider and on TTS voices installed on the viewer's device.
- Speaker diarization in Live mode uses LLM labelling + manual click-to-flip override to conserve free-tier STT credits; production can use Sarvam batch diarization (`with_diarization=True`).
- Family shared numbers and caregiver access are future scope.
- LLM output can be wrong; mitigated by mandatory doctor review, source-linked fields, and `needs_review` flags.
