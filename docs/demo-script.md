# Vaani — 3-Minute Live Product Demo Script

## Pre-demo reset (if needed)
```bash
python -m app.seed
```

## Storyboard (3 minutes)
1. **Homepage & Vaani Greeting (0:00 – 0:25):**
   - Open the live app (`/`). Highlight the calm glassmorphic UI, animated background, Doctor & Patient impact cards, and the interactive **Vaani** mascot in the corner.
   - Click **Start Consultation** — Vaani greets the doctor aloud (*"Hi Doctor, how are you? I'm ready to start with the consultation whenever you are."*) and transitions smoothly into `/console`.
2. **Voice-First Intake & Patient-Owned OTP (0:25 – 1:15):**
   - Say *"Hi Vaani, the patient's name is Sam 9876543210"* (or speak/enter `98765 43210` for returning patient Aarav Sharma).
   - Vaani fills the number, repeats it aloud, and waits for *"confirm"*.
   - Say *"confirm"* → OTP is sent (shown on the simulated patient phone + popup). Read the 6-digit code aloud or type it to unlock the patient's record.
3. **Pre-visit Brief & Continuous Consultation (1:15 – 2:10):**
   - For a returning patient, Vaani speaks the history summary and displays the **Story so far**, ongoing medicines, follow-up due, and verbatim Devanagari quotes. For a new patient, it confirms *"First visit — no previous records."*
   - Speak naturally during the consultation (or run the sample consultation); click any speaker tag if needed to flip `Doctor` / `Patient`.
   - Say **"the consultation is over now"** — Vaani stops recording, runs Groq extraction + medicine diff, and prompts: *"Hi doctor, the report is generated. Should I WhatsApp it or do you want to preview it?"*
4. **Doctor Approval, Patient Report & Close (2:10 – 3:00):**
   - Hover a field to show source-line traceability, resolve any `Check this` flag, and say **"WhatsApp it"** (or click **Approve & send**).
   - Open `/r/<token>`, toggle Hindi, press **Listen** and **Save as PDF**.
   - Close: *"Vaani never diagnoses or prescribes — every record is doctor-approved, and every data access key stays with the patient."*
