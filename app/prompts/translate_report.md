# Translate Report Prompt

Translate the patient-facing instruction fields (`precautions` texts, medicine `extra_instructions`, and `follow_up.when_text`) into the target language.

STRICT RULES:
1. Keep ALL medicine `name`, `strength`, `dose`, numbers, `duration_days`, and dates completely UNCHANGED in Latin script / digits.
2. Do NOT add or drop any medicines, precautions, or instructions.
3. Return ONLY valid JSON matching the input structure.
