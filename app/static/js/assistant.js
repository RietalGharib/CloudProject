// Bonus: chat box for the AI assistant. Plain DOM, no libraries; text is always
// inserted with textContent (never innerHTML), so model output can't inject markup.
// Chat messages persist in sessionStorage per signed-in user so switching tabs
// (e.g. to "My bookings") and returning keeps the conversation.
(function () {
  const chat = document.getElementById("chat");
  const form = document.getElementById("ask");
  const box = document.getElementById("message");
  const button = form.querySelector("button");
  const clearButton = document.getElementById("clear-chat");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const storageKey = "biolab_assistant_chat_" + (chat.dataset.userId || "anon");
  const history = [];
  const transcript = [];

  function save() {
    try {
      sessionStorage.setItem(
        storageKey,
        JSON.stringify({ history: history.slice(-20), transcript: transcript.slice(-40) }),
      );
    } catch (_err) {
      // Ignore storage quota or private-browsing restrictions.
    }
  }

  function add(role, text, steps, persist) {
    const li = document.createElement("li");
    li.className = "chat-msg chat-" + role;
    const p = document.createElement("p");
    p.textContent = text;
    li.appendChild(p);
    if (steps && steps.length) {
      const s = document.createElement("p");
      s.className = "chat-steps";
      s.textContent = "Tools used: " + steps.map(function (x) { return x.tool + (x.ok ? "" : " (refused)"); }).join(" → ");
      li.appendChild(s);
    }
    chat.appendChild(li);
    li.scrollIntoView({ block: "end" });
    if (persist) {
      transcript.push({ role: role, text: text, steps: steps || [] });
      save();
    }
    return li;
  }

  function restore() {
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (!raw) return;
      const saved = JSON.parse(raw);
      if (Array.isArray(saved.history)) {
        saved.history.forEach(function (item) {
          if (item && (item.role === "user" || item.role === "assistant") && typeof item.text === "string") {
            history.push({ role: item.role, text: item.text });
          }
        });
      }
      if (Array.isArray(saved.transcript)) {
        saved.transcript.forEach(function (item) {
          if (item && typeof item.role === "string" && typeof item.text === "string") {
            transcript.push({ role: item.role, text: item.text, steps: item.steps || [] });
            add(item.role, item.text, item.steps, false);
          }
        });
      }
    } catch (_err) {
      // Ignore malformed stored state.
    }
  }

  restore();

  if (clearButton) {
    clearButton.addEventListener("click", function () {
      history.length = 0;
      transcript.length = 0;
      chat.textContent = "";
      try { sessionStorage.removeItem(storageKey); } catch (_err) {}
      box.focus();
    });
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const message = box.value.trim();
    if (!message) return;
    add("user", message, null, true);
    box.value = "";
    button.disabled = true;
    const waiting = add("assistant", "Working on it…", null, false);
    try {
      const resp = await fetch(form.dataset.url || "ask", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify({ message: message, history: history.slice(-10) }),
      });
      const data = await resp.json().catch(function () { return {}; });
      waiting.remove();
      if (!resp.ok) {
        add("error", data.error || "Something went wrong. Try again.", null, true);
        return;
      }
      history.push({ role: "user", text: message }, { role: "assistant", text: data.answer });
      add("assistant", data.answer, data.steps, true);
    } catch (err) {
      waiting.remove();
      add("error", "Could not reach the server. Check your connection and try again.", null, true);
    } finally {
      button.disabled = false;
      box.focus();
    }
  });

  box.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); }
  });
})();
