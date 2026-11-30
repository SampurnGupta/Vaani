const token = window.location.pathname.split("/").filter(Boolean).pop();
let currentData = null;

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function renderSchedule(medicines) {
  const strip = document.getElementById("schedule-strip");
  if (!strip) return;
  const cols = {
    morning: { label: "Morning", items: [] },
    afternoon: { label: "Afternoon", items: [] },
    night: { label: "Night", items: [] },
  };
  for (const m of medicines || []) {
    const sched = m.schedule || {};
    const foodText = m.food ? `${m.food} food` : "";
    const chip = `<div class="schedule-chip"><span><strong>${esc(m.name)}</strong> ${esc(m.strength || "")} (${esc(m.dose || "as directed")})</span><span class="muted">${esc(foodText)}</span></div>`;
    if (sched.morning) cols.morning.items.push(chip);
    if (sched.afternoon) cols.afternoon.items.push(chip);
    if (sched.night) cols.night.items.push(chip);
  }
  strip.innerHTML = Object.values(cols)
    .map(
      (c) => `
      <div class="schedule-col">
        <h4>${c.label}</h4>
        ${c.items.length ? c.items.join("") : '<span class="muted">No medicines</span>'}
      </div>`
    )
    .join("");
}

function buildSpeechText(data) {
  const r = data.report || {};
  const parts = [`Visit summary for ${data.patient_name}.`];
  for (const m of r.medicines || []) {
    const times = [];
    if (m.schedule?.morning) times.push("morning");
    if (m.schedule?.afternoon) times.push("afternoon");
    if (m.schedule?.night) times.push("night");
    parts.push(
      `Medicine ${m.name} ${m.strength || ""}, ${m.dose || ""}, ${times.join(" and ") || m.frequency_text || ""}, ${m.food ? m.food + " food" : ""}, ${m.duration_days ? "for " + m.duration_days + " days" : ""}.`
    );
  }
  for (const p of r.precautions || []) parts.push(p.text);
  if (r.follow_up?.when_text || r.follow_up?.date) {
    parts.push(`Next visit: ${r.follow_up.date || r.follow_up.when_text}.`);
  }
  return parts.join(" ");
}

function toggleListen() {
  const status = document.getElementById("listen-status");
  const label = document.getElementById("listen-label");
  if (!("speechSynthesis" in window)) {
    if (status) status.textContent = "Text-to-speech is not supported in this browser.";
    return;
  }
  if (window.speechSynthesis.speaking) {
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      if (label) label.textContent = "Pause";
      if (status) status.textContent = "Reading aloud...";
    } else {
      window.speechSynthesis.pause();
      if (label) label.textContent = "Resume";
      if (status) status.textContent = "Paused";
    }
    return;
  }
  if (!currentData) return;

  const lang = document.getElementById("report-lang")?.value || currentData.language || "en-IN";
  const voices = window.speechSynthesis.getVoices();
  const hasLangVoice = voices.length === 0 || voices.some((v) => v.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()));
  if (!hasLangVoice && status) {
    status.textContent = `No ${lang} voice installed on this device; reading with default voice.`;
  }

  const utt = new SpeechSynthesisUtterance(buildSpeechText(currentData));
  utt.lang = lang;
  utt.rate = 1.2;
  utt.onstart = () => {
    if (label) label.textContent = "Pause";
    if (status && !status.textContent) status.textContent = `Reading (${lang})...`;
  };
  utt.onend = () => {
    if (label) label.textContent = "Listen";
    if (status) status.textContent = "Finished";
  };
  window.speechSynthesis.speak(utt);
}

async function loadReport(lang) {
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : "";
  const res = await fetch(`/api/r/${encodeURIComponent(token)}${qs}`);
  if (!res.ok) {
    document.getElementById("report-patient").textContent = "Report not found";
    return;
  }
  currentData = await res.json();
  document.getElementById("report-clinic").textContent = currentData.clinic_name;
  document.getElementById("report-patient").textContent = currentData.patient_name;
  document.getElementById("report-provenance").textContent = currentData.provenance;
  const langSel = document.getElementById("report-lang");
  if (langSel && !lang) langSel.value = currentData.language.startsWith("hi") ? "hi-IN" : "en-IN";

  const r = currentData.report || {};
  renderSchedule(r.medicines || []);

  const precEl = document.getElementById("precautions-list");
  if (precEl) {
    const items = r.precautions || [];
    precEl.innerHTML = items.length
      ? items.map((p) => `<li>${esc(p.text)}</li>`).join("")
      : '<li class="muted">No specific precautions recorded.</li>';
  }

  const fuEl = document.getElementById("next-visit-line");
  if (fuEl) {
    fuEl.textContent = r.follow_up?.date || r.follow_up?.when_text || "As needed";
  }
}

document.getElementById("report-lang")?.addEventListener("change", (e) => {
  window.speechSynthesis?.cancel();
  loadReport(e.target.value);
});
document.getElementById("btn-listen")?.addEventListener("click", toggleListen);
document.getElementById("btn-print")?.addEventListener("click", () => window.print());

loadReport();
