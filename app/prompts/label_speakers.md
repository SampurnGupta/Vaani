# Label Speakers Prompt

Assign `doctor` or `patient` to each transcript segment in a clinic consultation.

Rules:
1. Return ONLY JSON: `{"labels": [{"id": 1, "speaker": "doctor"}, ...]}`.
2. Do NOT modify segment text or ids.
3. Only use `"doctor"` or `"patient"`. If truly unclear, use `"doctor"` for questions/prescriptions and `"patient"` for symptom descriptions.
