# Vaani — Pitch Deck Notes (Factual Inputs)

## 1. Problem & Users
- **Primary user:** Independent GPs and small clinics in India operating without an EMR.
- **Secondary user:** Patients who forget verbal dosing instructions, lose paper slips, or prefer listening in their own language.

## 2. Solution & Safety Guardrails
- Voice-first workflow: Start -> OTP -> Pre-visit Brief -> Live Consult -> Doctor Review -> Approved Patient Report (`/r/<token>` + WhatsApp + Listen TTS).
- Zero audio persisted to disk; transcripts and structured JSON only.
- Mandatory doctor approval enforced at API level (`409 Conflict` before approval).
- Never prescribes, diagnoses, or fills unstated facts (`null` + `needs_review`).

## 3. Market Size Sources to Cite (look up exact figures before inserting into deck)
- National Health Profile / NITI Aayog / MoHFW outpatient & private clinic share in India.
- ABDM (Ayushman Bharat Digital Mission) clinic/facility registry adoption reports.
- TRAI / IAMAI smartphone & WhatsApp penetration in India.

## 4. Dependencies & Risks
- **Sarvam AI (`saaras:v4`):** Indian-language & Hinglish STT; risk: rate limits/cost at scale; mitigation: in-memory chunking, sample fallback.
- **Groq (`llama-3.3-70b-versatile`):** Fast structured extraction & summaries; risk: LLM hallucination/quota; mitigation: strict JSON schema + 1 retry + mandatory doctor review + deterministic fallback.
- **Twilio / WhatsApp Business Platform:** Patient delivery; risk: template approval & per-message cost; mitigation: `wa.me` deep-link fallback.

## 5. Launch Plan & Roadmap
- **Phase 1 (Pilot):** 5–10 single-doctor clinics; English + Hindi; DPDP Act 2023 consent & retention policy.
- **Phase 2:** WhatsApp Business API templates, SMS OTP, Sarvam batch diarization, regional languages (Tamil, Telugu, Bengali).
- **Phase 3:** Family caregiver access and ABDM-compatible export.
