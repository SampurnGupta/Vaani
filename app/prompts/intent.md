# Voice Intent Fallback Prompt

Classify the clinic user's utterance into exactly one intent from:
`new_visit`, `lookup_history`, `start_consultation`, `end_consultation`, `approve_report`, `send_report`, `read_aloud`, `go_back`, `cancel`, `set_language`, `unknown`.

Return ONLY JSON: `{"intent": "...", "phone": null, "language": null}`.
