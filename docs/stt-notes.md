# Sarvam AI STT Provider Notes (`saaras:v4`)

- **SDK:** `sarvamai` (`SarvamAI(api_subscription_key=...)`)
- **Endpoint / Method:** `client.speech_to_text.transcribe(file=..., model="saaras:v4", mode="codemix" | "transcribe", language_code=...)`
- **Transport:** Chunked REST via `MediaRecorder` (`audio/webm` or `audio/wav` in-memory `io.BytesIO`; zero audio written to disk).
- **Languages:** Supports 22 Indian languages + Indian English (`en-IN`, `hi-IN`, `ta-IN`, `te-IN`, `bn-IN`, etc.).
- **Code-mixing:** `mode="codemix"` handles Hinglish and mixed-script clinic speech; `mode="transcribe"` preserves native script.
- **Diarization:** Single-channel REST transcription does not guarantee speaker diarization; speaker labelling falls back to LLM (`label_speakers.md`) or manual click-to-flip in Phase 6.
- **Auth & Limits:** `api-subscription-key` header via `SARVAM_API_KEY` / `STT_API_KEY`. 401/403 (invalid key) and 429 (quota/rate limit) trigger friendly UI error + "Use sample consultation" fallback.
