# DESIGN.md: UI system

Goal: bright, calm, minimal, fast. It should look like a considered product, not a generic AI template. One accent colour, lots of whitespace, real typography, motion only where it explains state.

## Anti-patterns (do not do)
Purple/blue gradients, glassmorphism, neon glows, sparkle or robot icons, emoji as icons, chat-bubble layouts for the transcript, identical card grids, heavy drop shadows, dark mode, decorative stock illustrations, spinners where a skeleton fits.

## Tokens (CSS variables in `css/tokens.css`)
```
--bg:#FBFAF7;  --surface:#FFFFFF;  --ink:#14161A;  --ink-2:#5B6068;  --line:#E8E6E0;
--accent:#0F9D7A;  --accent-ink:#06483A;  --accent-soft:#E6F5F0;
--flag:#B7791F;  --flag-soft:#FFF4DC;  --error:#C0392B;  --error-soft:#FDECEA;
--radius-s:10px; --radius-m:16px; --radius-l:24px;
--shadow:0 1px 2px rgba(20,22,26,.06), 0 8px 24px rgba(20,22,26,.04);
--ease:cubic-bezier(.2,.8,.2,1); --t-fast:140ms; --t:200ms;
--space: 4px base (4, 8, 12, 16, 24, 32, 48, 72)
```
Verify WCAG AA contrast for text on every surface (`--ink-2` on `--bg`, white on `--accent`).

## Typography (self-hosted woff2, `font-display: swap`)
- Display and patient quotes: **Newsreader** (serif).
- UI: **Inter**.
- Indic scripts: **Noto Sans Devanagari**, and Tamil/Telugu/Bengali Noto Sans if those languages are enabled (use `unicode-range` or per-`lang` loading so Latin-only screens stay light).
- Indic scripts have no italics: for quotes in non-Latin scripts use upright text with a left accent border instead of italic.
- Scale: 14 / 16 / 20 / 28 / 44. Line-height 1.5 body, 1.15 display. Numbers use `font-variant-numeric: tabular-nums`.

## Layout
- Max width 1120px, generous margins. Doctor console = **stage (left, ~2/3)** + **patient rail (right, ~1/3)** showing name, masked phone, language, visit count. Collapses to a single column under 900px.
- One calm screen with four states: **Start, Consult, Review, Sent**. A separate **History** tab. A small mode badge ("Demo mode" or "Live") top right, and a quiet "Prototype: use fake data" note in the footer.

## Signature components
1. **Mic orb**: a 96px circle; states: idle (soft ring), listening (ring breathes with real audio level via AnalyserNode), thinking (slow rotating arc), error (flag colour). Space toggles. Label below always says what it is doing.
2. **Phone field**: 5-5 grouped, tabular numerals. Digits drop in one by one as spoken (120ms stagger); valid shows an accent tick; invalid does a small horizontal shake and an inline reason. Always editable; typing and speaking both work in parallel.
3. **Simulated patient phone** (OTP): a small phone frame showing an incoming message "Your Vaani code is 482917" with a subtle slide-in. Caption: "Demo: in production this arrives by SMS/WhatsApp."
4. **Command chips**: a row of quiet chips (New visit, History, End visit, Send, Read aloud). The recognised one fills with accent for 1.2s. This makes voice-first visible.
5. **Live transcript**: no bubbles. Lines with a thin speaker marker: Doctor in ink, Patient in accent. New words fade in (100ms). Auto-scroll with a "jump to latest" pill if the user scrolls up. `aria-live="polite"`.
6. **Pre-visit brief**: top "Story so far" paragraph (serif, 5 to 8 lines, date chips inline), then a row of three facts (Ongoing medicines, Follow-up due, Last visit), then the **timeline**: a thin vertical line, one node per visit; expanding a visit shows the patient's exact words (serif quote) and medicine chips.
7. **Report assembly (Review)**: fields appear section by section as extraction completes. Each field shows a small source marker; hover/focus highlights the source line in the transcript pane beside it. `needs_review` fields have a flag-soft background and an "Check this" label. A **"Changes since last visit"** strip shows added/stopped/changed medicines.
8. **Schedule strip** (patient report): three columns Morning / Afternoon / Night. Medicine chips sit in the cells with a tiny before/after/with-food icon (custom inline SVG, 1.5px stroke). Beneath it, precautions as a short list and the next-visit date as a prominent line. Rendered deterministically from structured data.
9. **WhatsApp preview**: a minimal bubble in a phone frame, with a short "sent" check animation. Beside it the `wa.me` button.
10. **Listen button**: pill with a speaker icon, shows progress while reading, pause/resume, language shown. If no voice for the language: a clear inline message, not a silent failure.

## Motion
150 to 250ms, `--ease`. Animate transform and opacity only. Skeleton loaders for brief, extraction and report. No auto-playing loops except the listening orb. Respect `prefers-reduced-motion` (replace motion with instant state change).

## Accessibility and robustness
- Keyboard: Tab order logical, visible focus ring (2px accent), Space = mic, Esc = cancel, Enter = confirm.
- Touch targets 44px minimum. `aria-live` on transcript and command chips. Labels for every control.
- Works at 1366x768 and 390x844. No horizontal scroll.
- No third-party requests from the browser; all assets under `app/static/`.
- Report page: readable at 320px, prints cleanly (print stylesheet: single column, no chrome, black on white, accent for headings only).

## Copy tone
Plain, warm, short. Doctor-facing labels are practical ("Start visit", "Approve and send"). Patient-facing report uses simple sentences. Never promise clinical outcomes.
