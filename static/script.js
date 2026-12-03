const gate = document.getElementById("gate");
const app = document.getElementById("app");
const gateForm = document.getElementById("gate-form");
const gateError = document.getElementById("gate-error");
const gateSubmit = document.getElementById("gate-submit");

const chatScroll = document.getElementById("chat-scroll");
const composer = document.getElementById("composer");
const composerInput = document.getElementById("composer-input");
const actionButtons = document.querySelectorAll(".action-btn");
const disconnectBtn = document.getElementById("disconnect");

function addMessage({ role = "system", text, isLoading = false, isError = false }) {
  const wrap = document.createElement("div");
  wrap.className = `msg msg-${role}${isLoading ? " msg-loading" : ""}${isError ? " msg-error" : ""}`;

  const avatar = document.createElement("div");
  avatar.className = "msg-avatar";
  avatar.textContent = role === "user" ? "You" : "IC";

  const body = document.createElement("div");
  body.className = "msg-body";
  const p = document.createElement("p");
  p.textContent = text;
  body.appendChild(p);

  wrap.appendChild(avatar);
  wrap.appendChild(body);
  chatScroll.appendChild(wrap);
  chatScroll.scrollTop = chatScroll.scrollHeight;
  return wrap;
}

function setButtonsDisabled(disabled) {
  actionButtons.forEach((b) => (b.disabled = disabled));
}

async function runAction(action, label) {
  setButtonsDisabled(true);
  const loadingMsg = addMessage({ role: "system", text: `${label}…`, isLoading: true });

  try {
    const res = await fetch(`/api/run/${action}`, { method: "POST" });
    const data = await res.json();
    loadingMsg.remove();

    if (!data.ok) {
      addMessage({ role: "system", text: data.error || "Something went wrong.", isError: true });
    } else {
      addMessage({ role: "system", text: data.output || "(No output returned.)" });
    }
  } catch (err) {
    loadingMsg.remove();
    addMessage({ role: "system", text: "Could not reach the server. Is it running?", isError: true });
  } finally {
    setButtonsDisabled(false);
  }
}

actionButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const action = btn.dataset.action;
    const labels = {
      fetch: "Fetching the latest unread email",
      summarize: "Summarizing the email",
      spam: "Checking for spam",
    };
    addMessage({ role: "user", text: btn.textContent.trim() });
    runAction(action, labels[action]);
  });
});

composer.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = composerInput.value.trim();
  if (!text) return;
  addMessage({ role: "user", text });
  composerInput.value = "";

  const lower = text.toLowerCase();
  if (lower.includes("spam")) {
    runAction("spam", "Checking for spam");
  } else if (lower.includes("summar")) {
    runAction("summarize", "Summarizing the email");
  } else if (lower.includes("fetch") || lower.includes("inbox") || lower.includes("latest") || lower.includes("unread")) {
    runAction("fetch", "Fetching the latest unread email");
  } else {
    addMessage({
      role: "system",
      text: "I can fetch your latest unread email, summarize it, or check it for spam — try one of the buttons on the left, or ask me directly.",
    });
  }
});

disconnectBtn.addEventListener("click", async () => {
  await fetch("/api/credentials", { method: "DELETE" });
  app.classList.add("hidden");
  gate.classList.remove("hidden");
  gateForm.reset();
});

gateForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  gateError.textContent = "";
  gateSubmit.disabled = true;
  gateSubmit.textContent = "Connecting…";

  const payload = {
    email: document.getElementById("f-email").value.trim(),
    app_password: document.getElementById("f-app-password").value.trim(),
    groq_api_key: document.getElementById("f-groq-key").value.trim(),
  };

  try {
    const res = await fetch("/api/credentials", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!data.ok) {
      gateError.textContent = data.error || "Could not save credentials.";
      gateSubmit.disabled = false;
      gateSubmit.textContent = "Connect";
      return;
    }

    gate.classList.add("hidden");
    app.classList.remove("hidden");
  } catch (err) {
    gateError.textContent = "Could not reach the server.";
    gateSubmit.disabled = false;
    gateSubmit.textContent = "Connect";
  }
});

// On load, check if a session is already connected (e.g. page refresh).
(async function checkExistingSession() {
  try {
    const res = await fetch("/api/credentials/status");
    const data = await res.json();
    if (data.connected) {
      gate.classList.add("hidden");
      app.classList.remove("hidden");
    }
  } catch (err) {
    /* server not reachable yet — stay on gate */
  }
})();
