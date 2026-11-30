const authModal = document.getElementById("auth-modal");
const authBtn = document.getElementById("btn-doctor-auth");
const authClose = document.getElementById("btn-auth-close");
const authForm = document.getElementById("auth-form");
const flowOverlay = document.getElementById("flow-transition");

function openModal() {
  authModal?.classList.remove("hidden");
  document.getElementById("auth-name")?.focus();
}

function closeModal() {
  authModal?.classList.add("hidden");
  authBtn?.focus();
}

authBtn?.addEventListener("click", openModal);
authClose?.addEventListener("click", closeModal);
authModal?.addEventListener("click", (e) => {
  if (e.target === authModal) closeModal();
});

authForm?.addEventListener("submit", (e) => {
  e.preventDefault();
  const docName = document.getElementById("auth-name")?.value?.trim() || "Dr. Demo";
  if (authBtn) authBtn.textContent = docName;
  closeModal();
});

function launchConsoleWithFlow(e) {
  e.preventDefault();
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    const utt = new SpeechSynthesisUtterance(
      "Hi Doctor, how are you? I'm ready to start with the consultation whenever you are."
    );
    utt.lang = "en-IN";
    utt.rate = 1.22;
    window.speechSynthesis.speak(utt);
  }
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced || !flowOverlay) {
    window.location.href = "/console?greeted=1";
    return;
  }
  flowOverlay.classList.add("is-active");
  setTimeout(() => {
    window.location.href = "/console?greeted=1";
  }, 1150);
}

document.getElementById("btn-launch-console")?.addEventListener("click", launchConsoleWithFlow);
document.getElementById("btn-open-console-top")?.addEventListener("click", launchConsoleWithFlow);

async function syncModeBadge() {
  const badge = document.getElementById("mode-badge");
  if (!badge) return;
  try {
    const res = await fetch("/api/config");
    if (!res.ok) return;
    const cfg = await res.json();
    badge.textContent = cfg.demo_mode ? "Demo mode" : "Live";
    badge.classList.toggle("is-live", !cfg.demo_mode);
  } catch {
    badge.textContent = "Offline";
  }
}

syncModeBadge();
