# Vaani — Product & Pitch Deck Notes

## 1. The Product Vision & Impact
- **Who it serves:** Independent GPs and small clinics across India running without an EMR, and patients who leave visits with handwritten slips they lose or cannot read.
- **Core promise:** *The doctor talks, the patient leaves with a clear, listenable record, and the next visit starts with full context—while the patient holds the key to their data.*

## 2. What Vaani Delivers Today
- **Hands-free Voice Companion:** Always-ready **Vaani** mascot (`"Vaani"` wake word / `Ctrl+M`) with natural voice feedback, eye-tracking, and speaking animation.
- **Voice-Driven Workflow:** Voice greeting → voice patient intake + phone repeat-back → voice confirmation → patient-verified OTP → continuous consultation capture → Groq speaker diarization & structured extraction → doctor approval → `/r/<token>` report + WhatsApp + **Listen** TTS + PDF.
- **Patient-Owned Access & Safety:**
  - Zero audio files stored on disk; transcripts and structured JSON only.
  - History endpoints locked behind patient OTP consent and 30-minute verified sessions.
  - Mandatory doctor approval enforced at the API level (`409 Conflict` before approval); unstated facts stay `null` and ambiguous items flag `needs_review`.
- **Engineering Results Achieved:** Self-hosted, zero-CDN web app (`5,600+` lines of authored code, `90` passing automated tests), containerized with Docker and ready for HTTPS deployment on Render.

## 3. Market Size Sources to Cite (verify exact figures before inserting)
- National Health Profile / NITI Aayog / MoHFW outpatient & private clinic share in India.
- ABDM (Ayushman Bharat Digital Mission) clinic/facility registry adoption reports.
- TRAI / IAMAI smartphone & WhatsApp penetration in India.

## 4. Dependencies & Mitigations
- **Sarvam AI (`saaras:v4`):** Indian-language & Hinglish (`codemix`) STT; mitigated via rolling in-memory chunks and sample fallback.
- **Groq (`openai/gpt-oss-20b`):** Low-latency speaker diarization, extraction, and summaries; mitigated via strict Pydantic validation, 1 repair retry, mandatory doctor review, and deterministic fallback.
- **WhatsApp (`wa.me` / Twilio) & Browser TTS:** Zero-friction delivery and keyless voice playback on the patient's device.

## 5. Production Roadmap
- **Near-term:** SMS/WhatsApp OTP delivery, WhatsApp Business API approved templates, Sarvam batch diarization (`with_diarization=True`), expanded regional languages (Tamil, Telugu, Bengali).
- **Scale:** Encryption at rest, DPDP Act 2023 retention controls, caregiver/family access, and ABDM-compatible health record export.
