import { MicCapture } from "/static/js/mic.js";

const STEPS = ["start", "consult", "review", "sent"];
let currentStep = "start";
let runtimeConfig = { demo_mode: true, modes: { stt: "demo" } };
let isListening = false;
let demoTimers = [];
let activeChallengeId = null;
let activeSessionToken = null;
let activePatient = null;
let activeVisitId = null;
let transcriptSegments = [];
let activeDraft = null;

function setStep(stepName) {
  currentStep = stepName;
  for (const s of STEPS) {
    const panel = document.getElementById(`panel-${s}`);
    if (panel) panel.classList.toggle("hidden", s !== stepName);
  }
  document.querySelectorAll(".step-pill").forEach((pill) => {
    pill.classList.toggle("is-active", pill.dataset.step === stepName);
  });
  document.getElementById("sim-phone-card")?.classList.toggle("hidden", stepName !== "start");
}

function setTab(tabName) {
  const isVisit = tabName === "visit";
  document.getElementById("tab-visit")?.setAttribute("aria-selected", String(isVisit));
  document.getElementById("tab-history")?.setAttribute("aria-selected", String(!isVisit));
  document.getElementById("visit-stepper")?.classList.toggle("hidden", !isVisit);
  document.getElementById("visit-view")?.classList.toggle("hidden", !isVisit);
  document.getElementById("history-view")?.classList.toggle("hidden", isVisit);
}

function formatFiveFive(digits) {
  const d = digits.slice(0, 10);
  return d.length > 5 ? `${d.slice(0, 5)} ${d.slice(5)}` : d;
}

function validatePhoneInput() {
  const input = document.getElementById("phone-input");
  const box = document.getElementById("phone-box");
  const icon = document.getElementById("phone-valid-icon");
  const reason = document.getElementById("phone-reason");
  if (!input || !box || !icon || !reason) return;

  const digits = input.value.replace(/\D/g, "");
  const valid = /^[6-9]\d{9}$/.test(digits);
  box.classList.toggle("is-valid", valid);
  box.classList.toggle("is-invalid", digits.length >= 10 && !valid);
  icon.classList.toggle("hidden", !valid);
  reason.textContent = digits.length >= 10 && !valid
    ? "Indian mobile numbers must start with 6, 7, 8, or 9"
    : "";
}

async function fillPhoneFromSpoken(text) {
  const input = document.getElementById("phone-input");
  if (!input) return;

  try {
    const res = await fetch("/api/phone/parse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!res.ok) return;
    const parsed = await res.json();
    const digits = (parsed.raw_digits || "").slice(-10);
    if (!digits) return;

    input.value = "";
    for (let i = 0; i < digits.length; i++) {
      const t = setTimeout(() => {
        input.value = formatFiveFive(digits.slice(0, i + 1));
        async function handleLookupAndOtp() {
  const phoneVal = document.getElementById("phone-input")?.value || "";
  const otpPanel = document.getElementById("otp-panel");
  const lookupStatus = document.getElementById("lookup-status");
  const newFields = document.getElementById("new-patient-fields");
  const simCode = document.getElementById("sim-otp-code");
  const otpErr = document.getElementById("otp-error");
  if (otpErr) otpErr.textContent = "";

  try {
    const lookupRes = await fetch("/api/patients/lookup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: phoneVal }),
    });
    const lookupData = await lookupRes.json();
    if (!lookupRes.ok) {
      showSttError(lookupData.detail || "Enter a valid 10-digit Indian mobile number.");
      return;
    }

    const otpRes = await fetch("/api/otp/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: lookupData.normalized_phone }),
    });
    const otpData = await otpRes.json();
    if (!otpRes.ok) {
      showSttError(otpData.detail || "Could not send OTP.");
      return;
    }

    activeChallengeId = otpData.challenge_id;
    if (simCode && otpData.demo_code) {
      simCode.textContent = otpData.demo_code;
      // Let the DOM paint the new code on the simulated phone before the blocking alert
      setTimeout(() => {
        window.alert(`Vaani Demo OTP for ${lookupData.normalized_phone}: ${otpData.demo_code}`);
      }, 60);
    }
    if (lookupStatus) {
      lookupStatus.textContent = lookupData.exists
        ? `Returning patient: ${lookupData.name}`
        : "New patient — enter name and consent below.";
    }
    newFields?.classList.toggle("hidden", Boolean(lookupData.exists));
    otpPanel?.classList.remove("hidden");
    document.getElementById("otp-code-input")?.focus();
  } catch {
    showSttError("Network error during lookup. Please try again.");
  }
}

function setAuthControlsEnabled(enabled) {
  const histTab = document.getElementById("tab-history");
  if (histTab) {
    histTab.disabled = !enabled;
    histTab.title = enabled ? "" : "Verify patient OTP first";
  }
  for (const cmd of ["history", "end_visit", "send", "read_aloud"]) {
    const chip = document.querySelector(`.cmd-chip[data-cmd="${cmd}"]`);
    if (chip) {
      chip.disabled = !enabled;
      chip.title = enabled ? "" : "Verify patient OTP first";
    }
  }
}

async function handleVerifyOtp() {
  const otpErr = document.getElementById("otp-error");
  if (otpErr) otpErr.textContent = "";
  if (!activeChallengeId) {
    if (otpErr) otpErr.textContent = "Request an OTP first.";
    return;
  }

  const code = (document.getElementById("otp-code-input")?.value || "").trim();
  const newFieldsVisible = !document.getElementById("new-patient-fields")?.classList.contains("hidden");
  const name = document.getElementById("patient-name-input")?.value?.trim() || null;
  const consent = Boolean(document.getElementById("patient-consent-checkbox")?.checked);
  const lang = document.getElementById("lang-select")?.value || "en-IN";

  try {
    const res = await fetch("/api/otp/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        challenge_id: activeChallengeId,
        code,
        name: newFieldsVisible ? name : null,
        consent: newFieldsVisible ? consent : false,
        preferred_language: lang,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      if (otpErr) otpErr.textContent = data.detail || "OTP verification failed.";
      return;
    }

    activeSessionToken = data.session_token;
    activePatient = data.patient;
    transcriptSegments = [];
    setAuthControlsEnabled(true);
    const railName = document.getElementById("rail-name");
    const railPhone = document.getElementById("rail-phone");
    if (railName) railName.textContent = data.patient.name;
    if (railPhone) railPhone.textContent = `${data.patient.phone} • ${data.is_new ? "New patient" : "Verified"}`;

    try {
      const vRes = await fetch("/api/visits", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${data.session_token}`,
        },
        body: JSON.stringify({ phone: data.patient.phone, report_language: lang }),
      });
      if (vRes.ok) {
        const vData = await vRes.json();
        activeVisitId = vData.visit_id;
      }
    } catch {
      // keep UI flowing even if offline
    }

    setStep("consult");
    await loadPatientBrief(data.patient.phone, data.session_token);
  } catch {
    if (otpErr) otpErr.textContent = "Network error verifying OTP.";
  }
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function formatStoryWithDateChips(summary) {
  return escapeHtml(summary)
    .replace(/\[(\d{4}-\d{2}-\d{2})\]/g, '<span class="date-chip">$1</span>')
    .replaceAll("\n", "<br>");
}

function renderBriefMarkup(brief) {
  if (!brief || brief.visit_count === 0) {
    return `<p class="muted" style="margin:0;">First visit — no previous records.</p>`;
  }

  const medsText = (brief.ongoing_medicines || []).length
    ? brief.ongoing_medicines.map((m) => `${m.name} ${m.strength || ""}`.trim()).join(", ")
    : "None active";
  const followUp = brief.follow_up_due || "Not specified";
  const lastVisit = brief.last_visit || "—";

  const nodesHtml = (brief.timeline || [])
    .map((v) => {
      const quotes = (v.symptoms || [])
        .filter((s) => s.patient_quote)
        .map((s) => `<blockquote class="patient-quote">${escapeHtml(s.patient_quote)}</blockquote>`)
        .join("");
      const meds = (v.medicines || [])
        .map((m) => `<span class="med-chip">${escapeHtml(m.name)} ${escapeHtml(m.strength || "")}</span>`)
        .join("");
      return `
        <details class="timeline-node" open>
          <summary style="cursor:pointer;"><strong>${escapeHtml(v.date)}</strong> — ${escapeHtml(v.diagnosis_stated || "Recorded visit")}</summary>
          ${quotes}
          <div class="row" style="margin-top:6px;">${meds || '<span class="muted">No medicines recorded</span>'}</div>
        </details>
      `;
    })
    .join("");

  return `
    <p class="story-card">${formatStoryWithDateChips(brief.summary)}</p>
    <div class="facts-row">
      <div class="fact-box"><div class="fact-label">Ongoing medicines</div><div class="fact-val">${escapeHtml(medsText)}</div></div>
      <div class="fact-box"><div class="fact-label">Follow-up due</div><div class="fact-val">${escapeHtml(followUp)}</div></div>
      <div class="fact-box"><div class="fact-label">Last visit</div><div class="fact-val tabular">${escapeHtml(lastVisit)}</div></div>
    </div>
    <div class="timeline">${nodesHtml}</div>
  `;
}

async function loadPatientBrief(phone, token) {
  const briefBody = document.getElementById("brief-body");
  const statusBadge = document.getElementById("brief-status-badge");
  const historyContent = document.getElementById("history-content");
  if (briefBody) {
    briefBody.innerHTML = '<div class="skeleton w-80"></div><div class="skeleton w-60"></div>';
  }

  try {
    const res = await fetch(`/api/patients/${encodeURIComponent(phone)}/brief`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) throw new Error("Failed to load brief");
    const brief = await res.json();
    const html = renderBriefMarkup(brief);
    if (briefBody) briefBody.innerHTML = html;
    if (historyContent) historyContent.innerHTML = html;
    if (statusBadge) {
      statusBadge.textContent = brief.visit_count
        ? `${brief.visit_count} prior visit(s)${brief.cached ? " • cached" : ""}`
        : "First visit";
    }
    if (window.vaaniSpeak && brief.patient) {
      if (brief.visit_count > 0) {
        window.vaaniSpeak(
          `Verified. ${brief.patient.name} has ${brief.visit_count} prior visits. Last visit was on ${brief.last_visit}.`
        );
      } else {
        window.vaaniSpeak(`Verified. This is ${brief.patient.name}'s first visit, no previous records.`);
      }
    }
  } catch {
    if (briefBody) briefBody.innerHTML = '<p class="muted">Unable to load pre-visit brief.</p>';
  }
}

validatePhoneInput();
      }, i * 120);
      demoTimers.push(t);
    }
  } catch {
    // ignore parse failure
  }
}

function showSttError(message) {
  const banner = document.getElementById("stt-banner");
  const msg = document.getElementById("stt-banner-msg");
  if (banner && msg) {
    msg.textContent = message;
    banner.classList.remove("hidden");
  }
  setOrbState("error", "Mic / STT fallback");
}

function hideSttError() {
  document.getElementById("stt-banner")?.classList.add("hidden");
}

function setOrbState(state, labelText) {
  for (const id of ["orb-start", "orb-consult"]) {
    const orb = document.getElementById(id);
    if (!orb) continue;
    orb.dataset.state = state;
    const label = orb.parentElement?.querySelector(".orb-label");
    if (label && labelText) label.textContent = labelText;
  }
}

function appendTranscriptLine(seg) {
  const box = document.getElementById("transcript-box");
  if (!box) return;
  if (transcriptSegments.length === 0) box.innerHTML = "";

  const nextId = seg.id || transcriptSegments.length + 1;
  const normalized = {
    id: nextId,
    speaker: seg.speaker || "unknown",
    text: seg.text || "",
    lang: seg.lang || (document.getElementById("lang-select")?.value || "en-IN"),
    t_start: seg.t_start || 0,
    t_end: seg.t_end || 0,
  };
  transcriptSegments.push(normalized);

  const line = document.createElement("div");
  line.className = "transcript-line";
  line.dataset.speaker = normalized.speaker;
  line.dataset.segmentId = String(nextId);

  const tag = document.createElement("button");
  tag.type = "button";
  tag.className = "speaker-tag";
  tag.style.cssText = "background:none;border:0;padding:0;text-align:left;cursor:pointer;";
  tag.title = "Click to flip Doctor / Patient";
  tag.textContent = normalized.speaker === "patient" ? "Patient" : normalized.speaker === "doctor" ? "Doctor" : "Speaker";
  tag.addEventListener("click", () => {
    normalized.speaker = normalized.speaker === "doctor" ? "patient" : "doctor";
    line.dataset.speaker = normalized.speaker;
    tag.textContent = normalized.speaker === "patient" ? "Patient" : "Doctor";
  });

  const body = document.createElement("span");
  body.textContent = normalized.text;
  line.appendChild(tag);
  line.appendChild(body);
  box.appendChild(line);

  const nearBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
  if (nearBottom) {
    box.scrollTop = box.scrollHeight;
  } else {
    document.getElementById("btn-jump-latest")?.classList.remove("hidden");
  }

  if (/(end visit|consultation khatam|consultation is over( now)?)[.!?]?$/i.test(normalized.text.trim())) {
    const chip = document.querySelector('.cmd-chip[data-cmd="end_visit"]');
    chip?.classList.add("is-recognised");
    setTimeout(() => chip?.classList.remove("is-recognised"), 1200);
    endVisitAndSave();
  }
}

function clearDemoTimers() {
  for (const t of demoTimers) clearTimeout(t);
  demoTimers = [];
}

async function runSamplePlayback() {
  clearDemoTimers();
  hideSttError();
  const lang = document.getElementById("lang-select")?.value || "en-IN";
  const res = await fetch(`/api/stt/sample?lang=${encodeURIComponent(lang)}`);
  if (!res.ok) return;
  const sample = await res.json();

  setOrbState("listening", "Playing sample...");
  if (currentStep === "start") {
    await fillPhoneFromSpoken(sample.phone_spoken || "9876543210");
  }

  const box = document.getElementById("transcript-box");
  if (box && currentStep === "consult") {
    box.innerHTML = "";
    transcriptSegments = [];
    const segs = sample.segments || [];
    segs.forEach((seg, idx) => {
      const t = setTimeout(() => {
        appendTranscriptLine(seg);
        if (idx === segs.length - 1) {
          isListening = false;
          setOrbState("idle", "Space to speak");
        }
      }, (idx + 1) * 700);
      demoTimers.push(t);
    });
  } else {
    const t = setTimeout(() => {
      isListening = false;
      setOrbState("idle", "Space to speak");
    }, 1400);
    demoTimers.push(t);
  }
}

const mic = new MicCapture({
  onLevel: (lvl) => {
    const orb = document.getElementById(currentStep === "consult" ? "orb-consult" : "orb-start");
    if (orb && isListening) {
      const scale = 1 + Math.min(0.12, lvl * 0.35);
      orb.style.transform = `scale(${scale.toFixed(3)})`;
    }
  },
  onChunk: async (blob) => {
    const lang = document.getElementById("lang-select")?.value || "en-IN";
    const fd = new FormData();
    fd.append("audio", blob, "chunk.webm");
    fd.append("lang", lang);
    try {
      const res = await fetch("/api/stt/chunk", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) {
        stopListening();
        showSttError(data.error || "STT unavailable. Use sample consultation.");
        return;
      }
      for (const ev of data.events || []) {
        if (currentStep === "start" && ev.text) {
          if (window.__vaaniProcessText) {
            await window.__vaaniProcessText(ev.text);
          } else {
            await fillPhoneFromSpoken(ev.text);
          }
        } else if (currentStep === "consult" && ev.text) {
          appendTranscriptLine(ev);
        }
      }
    } catch {
      stopListening();
      showSttError("Network error reaching STT. Use sample consultation.");
    }
  },
  onError: (msg) => {
    isListening = false;
    showSttError(msg);
  },
});

function stopListening() {
  isListening = false;
  clearDemoTimers();
  mic.stop();
  for (const id of ["orb-start", "orb-consult"]) {
    const orb = document.getElementById(id);
    if (orb) orb.style.transform = "";
  }
  setOrbState("idle", "Space to speak");
}

async function toggleListening() {
  if (isListening) {
    stopListening();
    return;
  }
  isListening = true;
  hideSttError();
  if (runtimeConfig.modes?.stt === "demo") {
    await runSamplePlayback();
  } else {
    setOrbState("listening", "Listening...");
    const ok = await mic.start();
    if (!ok) isListening = false;
  }
}

async function loadConfig() {
  const badge = document.getElementById("mode-badge");
  const noticeList = document.getElementById("notice-list");
  const langSelect = document.getElementById("lang-select");

  try {
    const res = await fetch("/api/config");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    runtimeConfig = await res.json();

    if (badge) {
      badge.textContent = runtimeConfig.demo_mode ? "Demo mode" : "Live";
      badge.classList.toggle("is-live", !runtimeConfig.demo_mode);
    }

    if (langSelect && Array.isArray(runtimeConfig.languages)) {
      langSelect.innerHTML = "";
      for (const lang of runtimeConfig.languages) {
        const opt = document.createElement("option");
        opt.value = lang.code;
        opt.textContent = lang.label;
        langSelect.appendChild(opt);
      }
    }

    if (noticeList) {
      const entries = Object.values(runtimeConfig.notices || {});
      noticeList.innerHTML = "";
      for (const msg of entries.length ? entries : ["All configured providers active."]) {
        const li = document.createElement("li");
        li.className = "notice-item";
        li.textContent = msg;
        noticeList.appendChild(li);
      }
    }
  } catch {
    if (badge) badge.textContent = "Offline";
  }
}

document.getElementById("tab-visit")?.addEventListener("click", () => setTab("visit"));
document.getElementById("tab-history")?.addEventListener("click", () => setTab("history"));
document.querySelectorAll(".step-pill").forEach((pill) => {
  pill.addEventListener("click", () => setStep(pill.dataset.step));
});
async function endVisitAndSave() {
  stopListening();
  setStep("review");
  const reviewFields = document.getElementById("review-fields");
  if (reviewFields) {
    reviewFields.innerHTML = '<div class="skeleton w-80"></div><div class="skeleton w-60"></div>';
  }

  if (activeVisitId && activeSessionToken) {
    try {
      const res = await fetch(`/api/visits/${activeVisitId}/transcript`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${activeSessionToken}`,
        },
        body: JSON.stringify({ segments: transcriptSegments, ended: true }),
      });
      if (res.ok) {
        const data = await res.json();
        transcriptSegments = data.segments || transcriptSegments;
      }

      const extRes = await fetch(`/api/visits/${activeVisitId}/extract`, {
        method: "POST",
        headers: { Authorization: `Bearer ${activeSessionToken}` },
      });
      if (extRes.ok) {
        const extData = await extRes.json();
        activeDraft = extData.draft;
        renderReview(extData.draft, extData.diff, extData.segments || transcriptSegments);
        window.vaaniSpeak?.(
          "Hi doctor, the report is generated. Should I WhatsApp it or do you want to preview it?"
        );
      }
    } catch {
      if (reviewFields) reviewFields.innerHTML = '<p class="muted">Extraction failed. Please retry.</p>';
    }
  }
}

function highlightSourceLines(ids) {
  document.querySelectorAll("#review-transcript .transcript-line").forEach((el) => {
    const sid = Number(el.dataset.segmentId);
    el.classList.toggle("is-highlighted", (ids || []).includes(sid));
  });
}

function updateApproveButtonState() {
  const btn = document.getElementById("btn-approve-send");
  if (!btn || !activeDraft) return;
  const hasFlagged =
    (activeDraft.symptoms || []).some((s) => s.needs_review) ||
    (activeDraft.medicines || []).some((m) => m.needs_review);
  btn.disabled = hasFlagged;
}

function renderReview(draft, diff, segments) {
  const diffEl = document.getElementById("review-diff");
  const fieldsEl = document.getElementById("review-fields");
  const txEl = document.getElementById("review-transcript");
  if (!draft || !fieldsEl) return;

  if (diffEl && diff) {
    const parts = [];
    (diff.added || []).forEach((m) => parts.push(`<span class="med-chip">+ ${escapeHtml(m.name)}</span>`));
    (diff.stopped || []).forEach((m) => parts.push(`<span class="med-chip" style="background:var(--error-soft);color:var(--error);">− ${escapeHtml(m.name)}</span>`));
    (diff.changed || []).forEach((c) => parts.push(`<span class="med-chip" style="background:var(--flag-soft);color:var(--flag);">~ ${escapeHtml(c.current.name)}</span>`));
    (diff.unchanged || []).forEach((m) => parts.push(`<span class="muted">${escapeHtml(m.name)} unchanged</span>`));
    diffEl.innerHTML = `<strong>Changes since last visit:</strong> ${parts.join(" ") || '<span class="muted">No prior medicines</span>'}`;
  }

  if (txEl) {
    txEl.innerHTML = (segments || [])
      .map(
        (s) => `
      <div class="transcript-line" data-speaker="${escapeHtml(s.speaker)}" data-segment-id="${s.id}">
        <span class="speaker-tag">${escapeHtml(s.speaker)}</span>
        <span>${escapeHtml(s.text)}</span>
      </div>`
      )
      .join("");
  }

  fieldsEl.innerHTML = "";
  const addFieldCard = (title, detail, sourceIds, itemObj) => {
    const card = document.createElement("div");
    card.className = `review-field${itemObj?.needs_review ? " needs-review" : ""}`;
    card.tabIndex = 0;
    card.addEventListener("mouseenter", () => highlightSourceLines(sourceIds));
    card.addEventListener("focus", () => highlightSourceLines(sourceIds));
    card.addEventListener("mouseleave", () => highlightSourceLines([]));

    const srcLabel = (sourceIds || []).length ? `Line #${sourceIds.join(", #")}` : "Unlinked";
    card.innerHTML = `
      <div class="row" style="justify-content: space-between;">
        <strong>${escapeHtml(title)}${itemObj?.needs_review ? ' <span class="flag-label">Check this</span>' : ""}</strong>
        <button class="source-tag" type="button">${escapeHtml(srcLabel)}</button>
      </div>
      <div class="muted">${escapeHtml(detail)}</div>
    `;
    if (itemObj?.needs_review) {
      const ackBtn = document.createElement("button");
      ackBtn.type = "button";
      ackBtn.className = "btn";
      ackBtn.style.cssText = "margin-top:8px;min-height:34px;font-size:13px;";
      ackBtn.textContent = "Mark checked";
      ackBtn.addEventListener("click", () => {
        itemObj.needs_review = false;
        renderReview(activeDraft, diff, segments);
      });
      card.appendChild(ackBtn);
    }
    fieldsEl.appendChild(card);
  };

  (draft.symptoms || []).forEach((s) =>
    addFieldCard(s.text, s.patient_quote ? `"${s.patient_quote}"` : "Symptom", s.source_segment_ids, s)
  );
  (draft.medicines || []).forEach((m) =>
    addFieldCard(
      `${m.name} ${m.strength || ""}`.trim(),
      [m.dose, m.frequency_text, m.food ? `${m.food} food` : null, m.duration_days ? `${m.duration_days} days` : null]
        .filter(Boolean)
        .join(" • ") || "Details incomplete — check transcript",
      m.source_segment_ids,
      m
    )
  );
  if (draft.follow_up?.when_text || draft.follow_up?.date) {
    addFieldCard("Follow-up", draft.follow_up.date || draft.follow_up.when_text, draft.follow_up.source_segment_ids, null);
  }

  updateApproveButtonState();
}

async function approveAndSend() {
  const errEl = document.getElementById("review-error");
  if (errEl) errEl.textContent = "";
  if (!activeVisitId || !activeSessionToken || !activeDraft) {
    setStep("sent");
    return;
  }
  try {
    await fetch(`/api/visits/${activeVisitId}/draft`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${activeSessionToken}`,
      },
      body: JSON.stringify(activeDraft),
    });
    const appRes = await fetch(`/api/visits/${activeVisitId}/approve`, {
      method: "POST",
      headers: { Authorization: `Bearer ${activeSessionToken}` },
    });
    const appData = await appRes.json();
    if (!appRes.ok) {
      if (errEl) errEl.textContent = appData.detail || "Resolve flagged items first.";
      return;
    }

    const sendRes = await fetch(`/api/visits/${activeVisitId}/send`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${activeSessionToken}`,
      },
      body: JSON.stringify({ channel: "whatsapp" }),
    });
    const sendData = sendRes.ok ? await sendRes.json() : {};
    renderSentPanel(activeDraft, appData, sendData);
    setStep("sent");
    window.vaaniSpeak?.("Report approved and ready on WhatsApp.");
  } catch {
    if (errEl) errEl.textContent = "Network error approving visit.";
  }
}

function renderSentPanel(draft, appData, sendData) {
  const strip = document.getElementById("sent-schedule-strip");
  if (strip && draft) {
    const cols = { morning: [], afternoon: [], night: [] };
    for (const m of draft.medicines || []) {
      const s = m.schedule || {};
      const chip = `<div class="schedule-chip"><span>${escapeHtml(m.name)} ${escapeHtml(m.strength || "")}</span><span class="muted">${escapeHtml(m.food ? m.food + " food" : "")}</span></div>`;
      if (s.morning) cols.morning.push(chip);
      if (s.afternoon) cols.afternoon.push(chip);
      if (s.night) cols.night.push(chip);
    }
    strip.innerHTML = [
      ["Morning", cols.morning],
      ["Afternoon", cols.afternoon],
      ["Night", cols.night],
    ]
      .map(
        ([label, items]) =>
          `<div class="schedule-col"><h4>${label}</h4>${items.length ? items.join("") : '<span class="muted">No medicines</span>'}</div>`
      )
      .join("");
  }

  const reportUrl = sendData.report_url || appData.report_url || "#";
  const openBtn = document.getElementById("btn-open-report");
  const waBtn = document.getElementById("btn-wa-me");
  const bubble = document.getElementById("sent-wa-bubble");
  const status = document.getElementById("sent-delivery-status");
  if (openBtn) openBtn.href = reportUrl;
  if (waBtn) waBtn.href = sendData.wa_me_url || "#";
  if (bubble) bubble.textContent = sendData.message || `Your visit summary is ready: ${reportUrl}`;
  if (status) status.textContent = sendData.delivery?.status || "Preview ready";

  document.getElementById("btn-copy-link")?.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(reportUrl);
      if (status) status.textContent = "Link copied!";
    } catch {
      // ignore clipboard error
    }
  });
  document.getElementById("btn-sent-print")?.addEventListener("click", () => window.print());
}

document.getElementById("btn-to-consult")?.addEventListener("click", () => setStep("consult"));
document.getElementById("btn-end-visit")?.addEventListener("click", endVisitAndSave);
document.getElementById("btn-consult-sample")?.addEventListener("click", async () => {
  isListening = true;
  await runSamplePlayback();
});
document.getElementById("btn-jump-latest")?.addEventListener("click", () => {
  const box = document.getElementById("transcript-box");
  if (box) box.scrollTop = box.scrollHeight;
  document.getElementById("btn-jump-latest")?.classList.add("hidden");
});
document.getElementById("btn-approve-send")?.addEventListener("click", approveAndSend);
document.getElementById("btn-new-visit")?.addEventListener("click", () => {
  activeChallengeId = null;
  activeSessionToken = null;
  activePatient = null;
  setAuthControlsEnabled(false);
  document.getElementById("otp-panel")?.classList.add("hidden");
  setStep("start");
});
document.getElementById("btn-lookup")?.addEventListener("click", handleLookupAndOtp);
document.getElementById("btn-verify-otp")?.addEventListener("click", handleVerifyOtp);
document.getElementById("btn-resend-otp")?.addEventListener("click", async () => {
  const otpInput = document.getElementById("otp-code-input");
  if (otpInput) otpInput.value = "";
  await handleLookupAndOtp();
});
document.getElementById("phone-input")?.addEventListener("input", validatePhoneInput);
document.getElementById("orb-start")?.addEventListener("click", toggleListening);
document.getElementById("orb-consult")?.addEventListener("click", toggleListening);
document.getElementById("btn-use-sample")?.addEventListener("click", async () => {
  isListening = true;
  await runSamplePlayback();
});

document.querySelectorAll(".cmd-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    if (chip.disabled) return;
    chip.classList.add("is-recognised");
    setTimeout(() => chip.classList.remove("is-recognised"), 1200);
    const cmd = chip.dataset.cmd;
    if (cmd === "new_visit") setStep("start");
    if (cmd === "history") setTab("history");
    if (cmd === "end_visit") endVisitAndSave();
    if (cmd === "send") approveAndSend();
    if (cmd === "read_aloud" && "speechSynthesis" in window && activeDraft) {
      const meds = (activeDraft.medicines || []).map((m) => `${m.name} ${m.strength || ""}`).join(", ");
      const utt = new SpeechSynthesisUtterance(meds ? `Medicines: ${meds}` : "No medicines recorded yet.");
      utt.lang = document.getElementById("lang-select")?.value || "en-IN";
      window.speechSynthesis.speak(utt);
    }
  });
});

document.addEventListener("keydown", (e) => {
  const tag = document.activeElement?.tagName;
  if (e.code === "Escape") {
    stopListening();
    return;
  }
  if (e.code === "Space" && tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT" && tag !== "BUTTON") {
    e.preventDefault();
    toggleListening();
  }
});

async function handleLookupAndOtp() {
  const phoneVal = document.getElementById("phone-input")?.value || "";
  const otpPanel = document.getElementById("otp-panel");
  const lookupStatus = document.getElementById("lookup-status");
  const newFields = document.getElementById("new-patient-fields");
  const simCode = document.getElementById("sim-otp-code");
  const otpErr = document.getElementById("otp-error");
  if (otpErr) otpErr.textContent = "";

  try {
    const lookupRes = await fetch("/api/patients/lookup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: phoneVal }),
    });
    const lookupData = await lookupRes.json();
    if (!lookupRes.ok) {
      showSttError(lookupData.detail || "Enter a valid 10-digit Indian mobile number.");
      return;
    }

    const otpRes = await fetch("/api/otp/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: lookupData.normalized_phone }),
    });
    const otpData = await otpRes.json();
    if (!otpRes.ok) {
      showSttError(otpData.detail || "Could not send OTP.");
      return;
    }

    activeChallengeId = otpData.challenge_id;
    if (simCode && otpData.demo_code) {
      simCode.textContent = otpData.demo_code;
      // Let the DOM paint the new code on the simulated phone before the blocking alert
      setTimeout(() => {
        window.alert(`Vaani Demo OTP for ${lookupData.normalized_phone}: ${otpData.demo_code}`);
      }, 60);
    }
    if (lookupStatus) {
      lookupStatus.textContent = lookupData.exists
        ? `Returning patient: ${lookupData.name}`
        : "New patient — enter name and consent below.";
    }
    newFields?.classList.toggle("hidden", Boolean(lookupData.exists));
    otpPanel?.classList.remove("hidden");
    document.getElementById("otp-code-input")?.focus();
  } catch {
    showSttError("Network error during lookup. Please try again.");
  }
}

function setAuthControlsEnabled(enabled) {
  const histTab = document.getElementById("tab-history");
  if (histTab) {
    histTab.disabled = !enabled;
    histTab.title = enabled ? "" : "Verify patient OTP first";
  }
  for (const cmd of ["history", "end_visit", "send", "read_aloud"]) {
    const chip = document.querySelector(`.cmd-chip[data-cmd="${cmd}"]`);
    if (chip) {
      chip.disabled = !enabled;
      chip.title = enabled ? "" : "Verify patient OTP first";
    }
  }
}

async function handleVerifyOtp() {
  const otpErr = document.getElementById("otp-error");
  if (otpErr) otpErr.textContent = "";
  if (!activeChallengeId) {
    if (otpErr) otpErr.textContent = "Request an OTP first.";
    return;
  }

  const code = (document.getElementById("otp-code-input")?.value || "").trim();
  const newFieldsVisible = !document.getElementById("new-patient-fields")?.classList.contains("hidden");
  const name = document.getElementById("patient-name-input")?.value?.trim() || null;
  const consent = Boolean(document.getElementById("patient-consent-checkbox")?.checked);
  const lang = document.getElementById("lang-select")?.value || "en-IN";

  try {
    const res = await fetch("/api/otp/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        challenge_id: activeChallengeId,
        code,
        name: newFieldsVisible ? name : null,
        consent: newFieldsVisible ? consent : false,
        preferred_language: lang,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      if (otpErr) otpErr.textContent = data.detail || "OTP verification failed.";
      return;
    }

    activeSessionToken = data.session_token;
    activePatient = data.patient;
    transcriptSegments = [];
    setAuthControlsEnabled(true);
    const railName = document.getElementById("rail-name");
    const railPhone = document.getElementById("rail-phone");
    if (railName) railName.textContent = data.patient.name;
    if (railPhone) railPhone.textContent = `${data.patient.phone} • ${data.is_new ? "New patient" : "Verified"}`;

    try {
      const vRes = await fetch("/api/visits", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${data.session_token}`,
        },
        body: JSON.stringify({ phone: data.patient.phone, report_language: lang }),
      });
      if (vRes.ok) {
        const vData = await vRes.json();
        activeVisitId = vData.visit_id;
      }
    } catch {
      // keep UI flowing even if offline
    }

    setStep("consult");
    await loadPatientBrief(data.patient.phone, data.session_token);
  } catch {
    if (otpErr) otpErr.textContent = "Network error verifying OTP.";
  }
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function formatStoryWithDateChips(summary) {
  return escapeHtml(summary)
    .replace(/\[(\d{4}-\d{2}-\d{2})\]/g, '<span class="date-chip">$1</span>')
    .replaceAll("\n", "<br>");
}

function renderBriefMarkup(brief) {
  if (!brief || brief.visit_count === 0) {
    return `<p class="muted" style="margin:0;">First visit — no previous records.</p>`;
  }

  const medsText = (brief.ongoing_medicines || []).length
    ? brief.ongoing_medicines.map((m) => `${m.name} ${m.strength || ""}`.trim()).join(", ")
    : "None active";
  const followUp = brief.follow_up_due || "Not specified";
  const lastVisit = brief.last_visit || "—";

  const nodesHtml = (brief.timeline || [])
    .map((v) => {
      const quotes = (v.symptoms || [])
        .filter((s) => s.patient_quote)
        .map((s) => `<blockquote class="patient-quote">${escapeHtml(s.patient_quote)}</blockquote>`)
        .join("");
      const meds = (v.medicines || [])
        .map((m) => `<span class="med-chip">${escapeHtml(m.name)} ${escapeHtml(m.strength || "")}</span>`)
        .join("");
      return `
        <details class="timeline-node" open>
          <summary style="cursor:pointer;"><strong>${escapeHtml(v.date)}</strong> — ${escapeHtml(v.diagnosis_stated || "Recorded visit")}</summary>
          ${quotes}
          <div class="row" style="margin-top:6px;">${meds || '<span class="muted">No medicines recorded</span>'}</div>
        </details>
      `;
    })
    .join("");

  return `
    <p class="story-card">${formatStoryWithDateChips(brief.summary)}</p>
    <div class="facts-row">
      <div class="fact-box"><div class="fact-label">Ongoing medicines</div><div class="fact-val">${escapeHtml(medsText)}</div></div>
      <div class="fact-box"><div class="fact-label">Follow-up due</div><div class="fact-val">${escapeHtml(followUp)}</div></div>
      <div class="fact-box"><div class="fact-label">Last visit</div><div class="fact-val tabular">${escapeHtml(lastVisit)}</div></div>
    </div>
    <div class="timeline">${nodesHtml}</div>
  `;
}

async function loadPatientBrief(phone, token) {
  const briefBody = document.getElementById("brief-body");
  const statusBadge = document.getElementById("brief-status-badge");
  const historyContent = document.getElementById("history-content");
  if (briefBody) {
    briefBody.innerHTML = '<div class="skeleton w-80"></div><div class="skeleton w-60"></div>';
  }

  try {
    const res = await fetch(`/api/patients/${encodeURIComponent(phone)}/brief`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) throw new Error("Failed to load brief");
    const brief = await res.json();
    const html = renderBriefMarkup(brief);
    if (briefBody) briefBody.innerHTML = html;
    if (historyContent) historyContent.innerHTML = html;
    if (statusBadge) {
      statusBadge.textContent = brief.visit_count
        ? `${brief.visit_count} prior visit(s)${brief.cached ? " • cached" : ""}`
        : "First visit";
    }
    if (window.vaaniSpeak && brief.patient) {
      if (brief.visit_count > 0) {
        window.vaaniSpeak(
          `Verified. ${brief.patient.name} has ${brief.visit_count} prior visits. Last visit was on ${brief.last_visit}.`
        );
      } else {
        window.vaaniSpeak(`Verified. This is ${brief.patient.name}'s first visit, no previous records.`);
      }
    }
  } catch {
    if (briefBody) briefBody.innerHTML = '<p class="muted">Unable to load pre-visit brief.</p>';
  }
}

validatePhoneInput();
loadConfig();

window.__vaaniConsole = {
  handleVoiceIntake: (name, phone) => {
    const nameInput = document.getElementById("patient-name-input");
    const phoneInput = document.getElementById("phone-input");
    if (name && nameInput) nameInput.value = name;
    if (phone && phoneInput) {
      const d = phone.replace(/\D/g, "").slice(-10);
      phoneInput.value = formatFiveFive(d);
      validatePhoneInput();
    }
    const spokenDigits = (phone || "").replace(/\D/g, "").slice(-10).split("").join(" ");
    const who = name ? `${name}, ` : "";
    if (window.vaaniSpeak && spokenDigits) {
      window.vaaniSpeak(`I heard ${who}phone ${spokenDigits}. Say confirm to send OTP.`);
    } else if (window.vaaniSpeak && name) {
      window.vaaniSpeak(`I heard patient name ${name}. Please say the 10-digit phone number.`);
    }
  },
  handleVoiceConfirm: async () => {
    await handleLookupAndOtp();
    if (window.vaaniSpeak && activeChallengeId) {
      window.vaaniSpeak("OTP sent. Please read the 6-digit code.");
    }
  },
  handleVoiceOtp: async (code) => {
    const otpInput = document.getElementById("otp-code-input");
    const consentBox = document.getElementById("patient-consent-checkbox");
    if (otpInput) otpInput.value = code;
    if (consentBox && !consentBox.checked && document.getElementById("patient-name-input")?.value?.trim()) {
      consentBox.checked = true;
    }
    await handleVerifyOtp();
  },
};

if (!window.location.search.includes("greeted=1")) {
  window.addEventListener(
    "pointerdown",
    () => {
      window.vaaniSpeak?.(
        "Hi Doctor, how are you? I'm ready to start with the consultation whenever you are."
      );
    },
    { once: true }
  );
}
