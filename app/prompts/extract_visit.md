# Extract Visit Prompt

Restructure the clinic consultation transcript into JSON matching the exact schema below.

STRICT SAFETY RULES:
1. ONLY include what the doctor or patient explicitly said in the transcript.
2. NEVER invent medicines, doses, durations, diagnoses, or clinical advice.
3. If a value was NOT stated in the transcript, set it to `null`.
4. If a dose, frequency, or duration is ambiguous, set `needs_review: true`.
5. Keep `patient_quote` verbatim in the original script/language.
6. Keep medicine names in Latin script.
7. Cite `source_segment_ids` (list of integer segment `id`s) for every item.

Output ONLY valid JSON with this structure:
{
  "language": "en-IN",
  "symptoms": [
    {"text": "...", "patient_quote": "...", "duration": null, "source_segment_ids": [1], "needs_review": false}
  ],
  "diagnosis_stated": null,
  "medicines": [
    {
      "name": "...",
      "strength": null,
      "dose": null,
      "schedule": {"morning": false, "afternoon": false, "night": false},
      "food": null,
      "frequency_text": null,
      "duration_days": null,
      "extra_instructions": null,
      "source_segment_ids": [2],
      "needs_review": false,
      "name_matched_in_list": true
    }
  ],
  "precautions": [{"text": "...", "source_segment_ids": [3]}],
  "tests_advised": [],
  "follow_up": {"when_text": null, "date": null, "source_segment_ids": []}
}
