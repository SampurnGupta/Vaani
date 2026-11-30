const ORB_STATES = [
  { state: "idle", label: "Idle (click to cycle)" },
  { state: "listening", label: "Listening..." },
  { state: "thinking", label: "Structuring..." },
  { state: "error", label: "Mic blocked" },
];
let orbIdx = 0;

document.getElementById("tour-orb")?.addEventListener("click", () => {
  orbIdx = (orbIdx + 1) % ORB_STATES.length;
  const cur = ORB_STATES[orbIdx];
  const orb = document.getElementById("tour-orb");
  const label = document.getElementById("tour-orb-label");
  if (orb) orb.dataset.state = cur.state;
  if (label) label.textContent = cur.label;
});

document.getElementById("tour-phone")?.addEventListener("input", (e) => {
  const digits = e.target.value.replace(/\D/g, "");
  const valid = /^[6-9]\d{9}$/.test(digits);
  const box = document.getElementById("tour-phone-box");
  const tick = document.getElementById("tour-phone-tick");
  const reason = document.getElementById("tour-phone-reason");
  box?.classList.toggle("is-valid", valid);
  box?.classList.toggle("is-invalid", digits.length >= 10 && !valid);
  tick?.classList.toggle("hidden", !valid);
  if (reason) {
    reason.textContent = digits.length >= 10 && !valid
      ? "Indian mobile numbers must start with 6, 7, 8, or 9"
      : "";
  }
});

const CMD_MESSAGES = {
  new_visit: "New visit: resets the phone input and starts a fresh patient session.",
  history: "History: opens the patient's OTP-protected visit timeline and story so far.",
  end_visit: "End visit: stops recording and runs structured extraction into the Review step.",
  send: "Send: approves the report and generates the WhatsApp link + public /r/<token> page.",
  read_aloud: "Read aloud: reads the patient's medicine schedule and precautions using browser speechSynthesis.",
};

function speakDemoSchedule() {
  const status = document.getElementById("tour-listen-status");
  const label = document.getElementById("tour-listen-label");
  if (!("speechSynthesis" in window)) {
    if (status) status.textContent = "Text-to-speech is not supported in this browser.";
    return;
  }
  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    if (label) label.textContent = "Listen (English)";
    if (status) status.textContent = "Stopped.";
    return;
  }
  const utt = new SpeechSynthesisUtterance(
    "Morning: Pantoprazole 40 milligrams before food. Night: Paracetamol 500 milligrams after food. Drink plenty of warm water and rest."
  );
  utt.lang = "en-IN";
  utt.rate = 1.22;
  utt.onstart = () => {
    if (label) label.textContent = "Stop listening";
    if (status) status.textContent = "Reading sample schedule aloud...";
  };
  utt.onend = () => {
    if (label) label.textContent = "Listen (English)";
    if (status) status.textContent = "Finished reading.";
  };
  window.speechSynthesis.speak(utt);
}

document.querySelectorAll("[data-tour-cmd]").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll("[data-tour-cmd]").forEach((c) => c.classList.remove("is-recognised"));
    chip.classList.add("is-recognised");
    const cmd = chip.dataset.tourCmd;
    const fb = document.getElementById("tour-cmd-feedback");
    if (fb) fb.textContent = CMD_MESSAGES[cmd] || "Command recognised.";
    if (cmd === "read_aloud") speakDemoSchedule();
    setTimeout(() => chip.classList.remove("is-recognised"), 1200);
  });
});

document.getElementById("tour-source-btn")?.addEventListener("click", () => {
  const line = document.querySelector('#tour-transcript .transcript-line[data-seg="3"]');
  if (line) {
    line.classList.add("is-highlighted");
    line.scrollIntoView({ behavior: "smooth", block: "nearest" });
    setTimeout(() => line.classList.remove("is-highlighted"), 1800);
  }
});

document.getElementById("tour-ack-btn")?.addEventListener("click", () => {
  document.getElementById("tour-review-card")?.classList.remove("needs-review");
  document.getElementById("tour-flag-label")?.classList.add("hidden");
  document.getElementById("tour-ack-btn")?.classList.add("hidden");
});

document.getElementById("tour-listen-btn")?.addEventListener("click", speakDemoSchedule);
