// Bonus: chat box for the AI assistant. Plain DOM, no libraries; text is always
// inserted with textContent (never innerHTML), so model output can't inject markup.
(function () {
  const chat = document.getElementById("chat");
  const form = document.getElementById("ask");
  const box = document.getElementById("message");
  const button = form.querySelector("button");
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const history = [];

  function add(role, text, steps) {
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
    return li;
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const message = box.value.trim();
    if (!message) return;
    add("user", message);
    box.value = "";
    button.disabled = true;
    const waiting = add("assistant", "Working on it…");
    try {
      const resp = await fetch(form.dataset.url || "ask", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify({ message: message, history: history.slice(-10) }),
      });
      const data = await resp.json().catch(function () { return {}; });
      waiting.remove();
      if (!resp.ok) {
        add("error", data.error || "Something went wrong. Try again.");
        return;
      }
      add("assistant", data.answer, data.steps);
      history.push({ role: "user", text: message }, { role: "assistant", text: data.answer });
    } catch (err) {
      waiting.remove();
      add("error", "Could not reach the server. Check your connection and try again.");
    } finally {
      button.disabled = false;
      box.focus();
    }
  });

  box.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); }
  });
})();
