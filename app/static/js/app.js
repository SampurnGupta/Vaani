import { MicCapture } from "/static/js/mic.js";

const STEPS = ["start", "consult", "review", "sent"];
let currentStep = "start";
let runtimeConfig = { demo_mode: true, modes: { stt: "demo" } };
let isListening = false;
let demoTimers = [];
let activeChallengeId = null;
let activeSessionToken = null;
let activePatient = null;

function setStep(stepName) {
  currentStep = stepName;
  for (const s of STEPS) {
    const panel = document.getElementById(`panel-${s}`);
    if (panel) panel.classList.toggle("hidden", s !== stepName);
  }
  document.querySelectorAll(".step-pill").forEach((pill) => {
    pill.classList.toggle("is-active", pill.dataset.step === stepName);
  });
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
    const railName = document.getElementById("rail-name");
    const railPhone = document.getElementById("rail-phone");
    if (railName) railName.textContent = data.patient.name;
    if (railPhone) railPhone.textContent = `${data.patient.phone} • ${data.is_new ? "New patient" : "Verified"}`;
    setStep("consult");
  } catch {
    if (otpErr) otpErr.textContent = "Network error verifying OTP.";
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
  const line = document.createElement("div");
  line.className = "transcript-line";
  line.dataset.speaker = seg.speaker || "unknown";
  const tag = document.createElement("span");
  tag.className = "speaker-tag";
  tag.textContent = seg.speaker === "patient" ? "Patient" : seg.speaker === "doctor" ? "Doctor" : "Speaker";
  const body = document.createElement("span");
  body.textContent = seg.text;
  line.appendChild(tag);
  line.appendChild(body);
  box.appendChild(line);
  box.scrollTop = box.scrollHeight;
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
          await fillPhoneFromSpoken(ev.text);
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
document.getElementById("btn-to-consult")?.addEventListener("click", () => setStep("consult"));
document.getElementById("btn-end-visit")?.addEventListener("click", () => {
  stopListening();
  setStep("review");
});
document.getElementById("btn-approve-send")?.addEventListener("click", () => setStep("sent"));
document.getElementById("btn-new-visit")?.addEventListener("click", () => {
  activeChallengeId = null;
  activeSessionToken = null;
  activePatient = null;
  document.getElementById("otp-panel")?.classList.add("hidden");
  setStep("start");
});
document.getElementById("btn-lookup")?.addEventListener("click", handleLookupAndOtp);
document.getElementById("btn-verify-otp")?.addEventListener("click", handleVerifyOtp);
document.getElementById("phone-input")?.addEventListener("input", validatePhoneInput);
document.getElementById("orb-start")?.addEventListener("click", toggleListening);
document.getElementById("orb-consult")?.addEventListener("click", toggleListening);
document.getElementById("btn-use-sample")?.addEventListener("click", async () => {
  isListening = true;
  await runSamplePlayback();
});

document.addEventListener("keydown", (e) => {
  const tag = document.activeElement?.tagName;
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
    const railName = document.getElementById("rail-name");
    const railPhone = document.getElementById("rail-phone");
    if (railName) railName.textContent = data.patient.name;
    if (railPhone) railPhone.textContent = `${data.patient.phone} • ${data.is_new ? "New patient" : "Verified"}`;
    setStep("consult");
  } catch {
    if (otpErr) otpErr.textContent = "Network error verifying OTP.";
  }
}

validatePhoneInput();
loadConfig();
