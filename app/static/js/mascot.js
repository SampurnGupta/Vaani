import { MicCapture } from "/static/js/mic.js";

function createMascotDock() {
  const dock = document.createElement("div");
  dock.className = "vaani-dock";
  dock.setAttribute("aria-label", "Universal voice assistant");

  dock.innerHTML = `
    <div id="vaani-mascot-pill" class="vaani-mascot-pill is-hidden" aria-live="polite">
      Press Ctrl+M or click Vaani to speak a command
    </div>
    <div class="vaani-mascot-stage">
      <button id="vaani-mascot-btn" class="vaani-mascot-btn" data-state="idle" type="button" title="Universal Voice Mic (Ctrl+M)" aria-label="Universal Voice Mic (Ctrl+M)">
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
          <ellipse class="mascot-eye" cx="24" cy="27" rx="3" ry="3.8" fill="#FFFFFF"/>
          <ellipse class="mascot-eye" cx="40" cy="27" rx="3" ry="3.8" fill="#FFFFFF"/>
          <path d="M24 38 Q32 43 40 38" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>
        </svg>
        <span class="vaani-shortcut-tag">Ctrl+M</span>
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
let hideTimer = null;

function showPill(text, persist = false) {
  if (!mascotPill) return;
  mascotPill.textContent = text;
  mascotPill.classList.remove("is-hidden");
  clearTimeout(hideTimer);
  if (!persist) {
    hideTimer = setTimeout(() => mascotPill.classList.add("is-hidden"), 3500);
  }
}

async function handleVoiceUtterance(text) {
  if (!text) return;
  showPill(`Heard: "${text}"`);

  const context = window.location.pathname.startsWith("/console") ? "start" : "home";
  try {
    const res = await fetch("/api/intent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, context }),
    });
    const intentData = res.ok ? await res.json() : { intent: "unknown" };

    if (intentData.intent === "go_home") {
      window.location.href = "/";
      return;
    }
    if (intentData.intent === "open_console" || intentData.intent === "start_consultation") {
      if (!window.location.pathname.startsWith("/console")) {
        window.location.href = "/console";
        return;
      }
      document.getElementById("btn-to-consult")?.click();
      return;
    }
    if (intentData.intent === "new_visit") {
      if (!window.location.pathname.startsWith("/console")) {
        window.location.href = "/console";
        return;
      }
      document.getElementById("btn-new-visit")?.click();
      return;
    }
    if (intentData.intent === "lookup_history") {
      if (intentData.phone && document.getElementById("phone-input")) {
        document.getElementById("phone-input").value = intentData.phone.replace("+91", "");
        document.getElementById("phone-input").dispatchEvent(new Event("input"));
        document.getElementById("btn-lookup")?.click();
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
    if (intentData.intent === "read_aloud") {
      document.querySelector('.cmd-chip[data-cmd="read_aloud"]')?.click();
      document.getElementById("btn-listen")?.click();
      return;
    }

    // Otherwise check if user spoke a phone number
    const phoneInput = document.getElementById("phone-input");
    if (phoneInput) {
      const pRes = await fetch("/api/phone/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (pRes.ok) {
        const pData = await pRes.json();
        if (pData.raw_digits && pData.raw_digits.length >= 4) {
          const d = pData.raw_digits.slice(-10);
          phoneInput.value = d.length > 5 ? `${d.slice(0, 5)} ${d.slice(5)}` : d;
          phoneInput.dispatchEvent(new Event("input"));
        }
      }
    }
  } catch {
    showPill("Voice command could not be processed.");
  }
}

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

async function toggleUniversalMic() {
  if (listening) {
    listening = false;
    universalMic.stop();
    if (mascotBtn) {
      mascotBtn.dataset.state = "idle";
      mascotBtn.style.transform = "";
    }
    showPill("Voice mic paused.");
    return;
  }

  listening = true;
  if (mascotBtn) mascotBtn.dataset.state = "listening";
  showPill("Listening for any command (Ctrl+M to stop)...", true);
  const ok = await universalMic.start();
  if (!ok) {
    listening = false;
    if (mascotBtn) mascotBtn.dataset.state = "idle";
  }
}

mascotBtn?.addEventListener("click", toggleUniversalMic);
mascotBtn?.addEventListener("mouseenter", () => {
  if (!listening) showPill("Universal Voice Mic (Ctrl+M)");
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey || e.altKey) && e.key.toLowerCase() === "m") {
    e.preventDefault();
    toggleUniversalMic();
  }
});
