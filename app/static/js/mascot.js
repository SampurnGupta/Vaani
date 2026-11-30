import { MicCapture } from "/static/js/mic.js";

function createMascotDock() {
  const dock = document.createElement("div");
  dock.className = "vaani-dock";
  dock.setAttribute("aria-label", "Vaani voice assistant");

  dock.innerHTML = `
    <div id="vaani-mascot-pill" class="vaani-mascot-pill" aria-live="polite">
      Vaani ready — say "Vaani" or press Ctrl+M
    </div>
    <div class="vaani-mascot-stage">
      <button id="vaani-mascot-btn" class="vaani-mascot-btn" data-state="idle" type="button" title="Vaani Voice Assistant (Say 'Vaani' or Ctrl+M)" aria-label="Vaani Voice Assistant">
        <span class="vaani-mascot-ring" aria-hidden="true"></span>
        <svg class="vaani-mascot-svg" viewBox="0 0 64 64" aria-hidden="true">
          <defs>
            <linearGradient id="vaaniOrbGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#14B88F"/>
              <stop offset="100%" stop-color="#0A7A5E"/>
            </linearGradient>
          </defs>
          <circle class="mascot-wave" cx="32" cy="32" r="28" fill="url(#vaaniOrbGrad)"/>
          <circle cx="32" cy="32" r="22" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/>
          <g class="mascot-eye-group">
            <ellipse cx="23.5" cy="26.5" rx="4.2" ry="4.8" fill="#FFFFFF"/>
            <ellipse cx="40.5" cy="26.5" rx="4.2" ry="4.8" fill="#FFFFFF"/>
            <circle class="mascot-pupil" cx="23.5" cy="26.5" r="2.1" fill="#06483A"/>
            <circle class="mascot-pupil" cx="40.5" cy="26.5" r="2.1" fill="#06483A"/>
          </g>
          <path class="mascot-mouth-idle" d="M24 38 Q32 43 40 38" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>
          <ellipse class="mascot-mouth-speak" cx="32" cy="39" rx="5.5" ry="3.5" fill="#FFFFFF"/>
        </svg>
        <span class="vaani-shortcut-tag">Vaani</span>
      </button>
    </div>
  `;

  document.body.appendChild(dock);
  return {
    btn: document.getElementById("vaani-mascot-btn"),
    pill: document.getElementById("vaani-mascot-pill"),
  };
}

const { btn: mascotBtn, pill: mascotPill } = createMascotDock();
let listening = false;
let wakeStarted = false;
let greetedThisLoad = false;
let hideTimer = null;

function showPill(text, persist = false) {
  if (!mascotPill) return;
  mascotPill.textContent = text;
  mascotPill.classList.remove("is-hidden");
  clearTimeout(hideTimer);
  if (!persist) {
    hideTimer = setTimeout(() => mascotPill.classList.add("is-hidden"), 4500);
  }
}

export function vaaniSpeak(text) {
  if (!text || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utt = new SpeechSynthesisUtterance(text);
  utt.lang = "en-IN";
  utt.rate = 1.22;
  utt.onstart = () => {
    if (mascotBtn) mascotBtn.dataset.state = "speaking";
  };
  utt.onend = () => {
    if (mascotBtn) mascotBtn.dataset.state = listening ? "listening" : "idle";
  };
  window.speechSynthesis.speak(utt);
}

window.vaaniSpeak = vaaniSpeak;

function getVoiceContext() {
  if (!window.location.pathname.startsWith("/console")) return "home";
  const otpPanel = document.getElementById("otp-panel");
  const startPanel = document.getElementById("panel-start");
  if (startPanel && !startPanel.classList.contains("hidden") && otpPanel && !otpPanel.classList.contains("hidden")) {
    return "otp";
  }
  const consultPanel = document.getElementById("panel-consult");
  if (consultPanel && !consultPanel.classList.contains("hidden")) return "consult";
  const reviewPanel = document.getElementById("panel-review");
  if (reviewPanel && !reviewPanel.classList.contains("hidden")) return "review";
  return "start";
}

export async function handleVoiceUtterance(text) {
  if (!text) return;
  showPill(`Heard: "${text}"`);
  const context = getVoiceContext();

  try {
    const res = await fetch("/api/intent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, context }),
    });
    const intentData = res.ok ? await res.json() : { intent: "unknown" };
    const hooks = window.__vaaniConsole || {};

    if (intentData.intent === "go_home") {
      sessionStorage.setItem("vaani_active", listening ? "1" : "0");
      window.location.href = "/";
      return;
    }
    if (intentData.intent === "open_console" || intentData.intent === "start_consultation") {
      sessionStorage.setItem("vaani_active", "1");
      if (!window.location.pathname.startsWith("/console")) {
        window.location.href = "/console?greeted=1";
        return;
      }
      document.getElementById("btn-to-consult")?.click();
      return;
    }
    if (intentData.intent === "intake_patient" && hooks.handleVoiceIntake) {
      hooks.handleVoiceIntake(intentData.name, intentData.phone);
      return;
    }
    if (intentData.intent === "confirm" && hooks.handleVoiceConfirm) {
      await hooks.handleVoiceConfirm();
      return;
    }
    if (intentData.intent === "otp_code" && intentData.otp_code && hooks.handleVoiceOtp) {
      await hooks.handleVoiceOtp(intentData.otp_code);
      return;
    }
    if (intentData.intent === "new_visit") {
      if (!window.location.pathname.startsWith("/console")) {
        sessionStorage.setItem("vaani_active", "1");
        window.location.href = "/console?greeted=1";
        return;
      }
      document.getElementById("btn-new-visit")?.click();
      return;
    }
    if (intentData.intent === "lookup_history") {
      if (intentData.phone && hooks.handleVoiceIntake) {
        hooks.handleVoiceIntake(null, intentData.phone);
      } else {
        document.getElementById("tab-history")?.click();
      }
      return;
    }
    if (intentData.intent === "end_consultation") {
      document.getElementById("btn-end-visit")?.click();
      return;
    }
    if (intentData.intent === "approve_report" || intentData.intent === "send_report") {
      document.getElementById("btn-approve-send")?.click();
      return;
    }
    if (intentData.intent === "preview_report") {
      const openBtn = document.getElementById("btn-open-report");
      if (openBtn && openBtn.getAttribute("href") && openBtn.getAttribute("href") !== "#") {
        window.open(openBtn.getAttribute("href"), "_blank", "noopener");
      } else {
        document.getElementById("review-fields")?.scrollIntoView({ behavior: "smooth" });
        vaaniSpeak("Showing report preview on screen. Say WhatsApp it when ready to send.");
      }
      return;
    }
    if (intentData.intent === "read_aloud") {
      document.querySelector('.cmd-chip[data-cmd="read_aloud"]')?.click();
      document.getElementById("btn-listen")?.click();
      return;
    }
  } catch {
    showPill("Voice command could not be processed.");
  }
}

window.__vaaniProcessText = handleVoiceUtterance;

const universalMic = new MicCapture({
  onLevel: (lvl) => {
    if (mascotBtn && listening) {
      const s = 1 + Math.min(0.14, lvl * 0.4);
      mascotBtn.style.transform = `scale(${s.toFixed(3)})`;
    }
  },
  onChunk: async (blob) => {
    const lang = document.getElementById("lang-select")?.value || "en-IN";
    const fd = new FormData();
    fd.append("audio", blob, "universal.webm");
    fd.append("lang", lang);
    try {
      const res = await fetch("/api/stt/chunk", { method: "POST", body: fd });
      const data = await res.json();
      if (res.ok && Array.isArray(data.events)) {
        for (const ev of data.events) {
          if (ev.text) await handleVoiceUtterance(ev.text);
        }
      }
    } catch {
      // ignore transient chunk error
    }
  },
  onError: (msg) => {
    listening = false;
    if (mascotBtn) mascotBtn.dataset.state = "idle";
    showPill(msg);
  },
});

async function toggleUniversalMic(forceStart = false, isAuto = false) {
  if (listening && !forceStart) {
    listening = false;
    sessionStorage.setItem("vaani_explicit_off", "1");
    universalMic.stop();
    if (mascotBtn) {
      mascotBtn.dataset.state = "idle";
      mascotBtn.style.transform = "";
    }
    showPill("Vaani paused. Say 'Vaani' or press Ctrl+M.");
    return;
  }
  if (listening) return;

  listening = true;
  if (!isAuto) sessionStorage.removeItem("vaani_explicit_off");
  if (mascotBtn) mascotBtn.dataset.state = "listening";
  showPill("Vaani is listening...", true);
  const ok = await universalMic.start();
  if (!ok) {
    listening = false;
    if (mascotBtn) mascotBtn.dataset.state = "idle";
  }
}

function startWakeWordListener() {
  if (wakeStarted) return;
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) return;
  wakeStarted = true;

  const rec = new SpeechRec();
  rec.continuous = true;
  rec.interimResults = false;
  rec.lang = "en-IN";

  rec.onresult = async (event) => {
    const last = event.results[event.results.length - 1];
    if (!last || !last[0]) return;
    const transcript = String(last[0].transcript || "").trim();
    if (!transcript) return;

    if (/\b(vaani|vani|hi vaani|hey vaani)\b/i.test(transcript)) {
      const remainder = transcript.replace(/^.*?\b(hi\s+|hey\s+)?(vaani|vani)\b[,:\s]*/i, "").trim();
      if (remainder) {
        await handleVoiceUtterance(remainder);
      } else {
        vaaniSpeak("Yes Doctor, I am listening.");
        await toggleUniversalMic(true);
      }
    } else if (listening) {
      await handleVoiceUtterance(transcript);
    }
  };

  rec.onend = () => {
    setTimeout(() => {
      try {
        rec.start();
      } catch {
        // ignore if already started
      }
    }, 500);
  };

  try {
    rec.start();
  } catch {
    wakeStarted = false;
  }
}

function greetOnLoad() {
  if (greetedThisLoad) return;
  greetedThisLoad = true;
  if (!window.location.search.includes("greeted=1")) {
    vaaniSpeak("Hi Doctor, how are you? I'm ready to start with the consultation whenever you are.");
  }
}

mascotBtn?.addEventListener("click", () => {
  toggleUniversalMic();
  startWakeWordListener();
});
mascotBtn?.addEventListener("mouseenter", () => {
  if (!listening) showPill("Say 'Vaani' or click to speak (Ctrl+M)");
});

// Interactive cursor eye-tracking for Vaani mascot
document.addEventListener("pointermove", (e) => {
  if (!mascotBtn || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const rect = mascotBtn.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;
  const dx = Math.max(-1.8, Math.min(1.8, (e.clientX - cx) / 140));
  const dy = Math.max(-1.8, Math.min(1.8, (e.clientY - cy) / 140));
  mascotBtn.querySelectorAll(".mascot-pupil").forEach((p) => {
    p.style.transform = `translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px)`;
  });
});

mascotBtn?.addEventListener("dblclick", () => {
  vaaniSpeak("Hi Doctor, I am Vaani. I am ready whenever you are.");
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey || e.altKey) && e.key.toLowerCase() === "m") {
    e.preventDefault();
    toggleUniversalMic();
  }
});

function triggerVaaniShortcut(isAuto = false) {
  if (sessionStorage.getItem("vaani_explicit_off") === "1") return;
  document.dispatchEvent(
    new KeyboardEvent("keydown", { key: "m", ctrlKey: true, bubbles: true })
  );
  if (isAuto && !listening) {
    toggleUniversalMic(true, true);
  }
}

window.addEventListener("DOMContentLoaded", () => {
  greetOnLoad();
  startWakeWordListener();
  triggerVaaniShortcut(true);
});

window.addEventListener(
  "pointerdown",
  () => {
    greetOnLoad();
    startWakeWordListener();
    if (!listening && sessionStorage.getItem("vaani_explicit_off") !== "1") {
      toggleUniversalMic(true, true);
    }
  },
  { once: true }
);
