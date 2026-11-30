# Vaani — 3-Minute Demo Script

## Pre-demo reset
```bash
python -m app.seed
```

## Storyboard (3 minutes)
1. **Problem & Homepage (0:00 – 0:20):**
   - Open `http://localhost:3000`. Highlight Doctor & Patient pain points and the `Demo mode` badge.
   - Click **Start Consultation** (voice-to-text flowing transition into `/console`).
2. **First Visit / New Patient by Voice & Keys (0:20 – 1:30):**
   - Press Space (or click the Mic orb) to fill a phone number, or type `9988776655`.
   - Click **Look up & send OTP**, show the 6-digit code arriving on the **Simulated Patient Phone**, enter name + consent checkbox, and verify OTP.
   - Run the English sample consultation, show live transcript + click-to-flip speaker tag, click **End visit & extract**.
   - On Review, hover a medicine to highlight its source line, clear any `Check this` flag, and click **Approve & send**.
3. **Revisit with Pre-visit Brief (1:30 – 2:20):**
   - Start a new visit for seeded patient `98765 43210` (Aarav Sharma).
   - Verify OTP and show the **Pre-visit Brief**: "Story so far" with date chips, 3-fact strip, and expandable timeline with verbatim Devanagari quotes.
4. **Patient Report, Listen & Safety Close (2:20 – 2:50):**
   - Open `/r/<token>` (or `/r/demo-seed-aarav-v3`), toggle Hindi, press **Listen** and **Save as PDF**.
   - Close on safety: *"Vaani never diagnoses or prescribes — it only records, structures, and remembers what the doctor said."*
