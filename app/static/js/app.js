const STEPS = ["start", "consult", "review", "sent"];

function setStep(stepName) {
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

async function loadConfig() {
  const badge = document.getElementById("mode-badge");
  const noticeList = document.getElementById("notice-list");
  const langSelect = document.getElementById("lang-select");

  try {
    const res = await fetch("/api/config");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const cfg = await res.json();

    if (badge) {
      badge.textContent = cfg.demo_mode ? "Demo mode" : "Live";
      badge.classList.toggle("is-live", !cfg.demo_mode);
    }

    if (langSelect && Array.isArray(cfg.languages)) {
      langSelect.innerHTML = "";
      for (const lang of cfg.languages) {
        const opt = document.createElement("option");
        opt.value = lang.code;
        opt.textContent = lang.label;
        langSelect.appendChild(opt);
      }
    }

    if (noticeList) {
      const entries = Object.values(cfg.notices || {});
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
document.getElementById("btn-end-visit")?.addEventListener("click", () => setStep("review"));
document.getElementById("btn-approve-send")?.addEventListener("click", () => setStep("sent"));
document.getElementById("btn-new-visit")?.addEventListener("click", () => setStep("start"));
document.getElementById("phone-input")?.addEventListener("input", validatePhoneInput);

validatePhoneInput();
loadConfig();
