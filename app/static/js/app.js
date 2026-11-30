async function loadConfig() {
  const badge = document.getElementById("mode-badge");
  const summary = document.getElementById("mode-summary");
  const noticeList = document.getElementById("notice-list");

  try {
    const res = await fetch("/api/config");
    if (!res.ok) {
      throw new Error(`Config request failed (${res.status})`);
    }
    const cfg = await res.json();

    if (cfg.demo_mode) {
      badge.textContent = "Demo mode";
      badge.classList.remove("is-live");
      summary.textContent = "Running in Demo mode with synthetic data. No API keys required.";
    } else {
      badge.textContent = "Live";
      badge.classList.add("is-live");
      summary.textContent = "Live providers enabled.";
    }

    const entries = Object.values(cfg.notices || {});
    noticeList.innerHTML = "";
    if (entries.length === 0) {
      const li = document.createElement("li");
      li.className = "notice-item";
      li.textContent = "All configured providers active.";
      noticeList.appendChild(li);
    } else {
      for (const msg of entries) {
        const li = document.createElement("li");
        li.className = "notice-item";
        li.textContent = msg;
        noticeList.appendChild(li);
      }
    }
  } catch (err) {
    badge.textContent = "Offline";
    summary.textContent = "Unable to reach server. Please try again.";
  }
}

loadConfig();
