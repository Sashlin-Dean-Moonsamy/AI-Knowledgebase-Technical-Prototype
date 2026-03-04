import {
  apiFetch,
  requireAuth,
  attachLogoutHandler,
  showUserIndicator,
} from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  attachLogoutHandler();
  showUserIndicator();

  const form = document.getElementById("search-form");
  const messageEl = document.getElementById("search-message");
  const resultsEl = document.getElementById("results");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    messageEl.textContent = "";
    messageEl.className = "message";
    resultsEl.innerHTML = "";

    const query = document.getElementById("query").value.trim();
    const algorithm = document.getElementById("algorithm").value;

    if (!query) {
      messageEl.textContent = "Query is required.";
      messageEl.className = "message error";
      return;
    }

    const submitBtn = form.querySelector("button[type=submit]");
    submitBtn.disabled = true;

    try {
      const res = await apiFetch("/search/", {
        method: "POST",
        body: JSON.stringify({ query, algorithm }),
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        const detail =
          data.detail ||
          Object.values(data).flat().join(" ") ||
          "Search failed.";
        messageEl.textContent = detail;
        messageEl.className = "message error";
        return;
      }

      if (!Array.isArray(data) || data.length === 0) {
        messageEl.textContent = "No results found.";
        messageEl.className = "message";
        return;
      }

      data.forEach((item) => {
        const container = document.createElement("article");
        container.className = "result-item";

        const score = document.createElement("div");
        score.className = "result-score";
        score.textContent = `Score: ${item.score.toFixed(4)}`;

        const text = document.createElement("div");
        text.className = "result-text";
        text.textContent = item.text;

        container.appendChild(score);
        container.appendChild(text);
        resultsEl.appendChild(container);
      });
    } catch (err) {
      messageEl.textContent = "Network error while searching.";
      messageEl.className = "message error";
    } finally {
      submitBtn.disabled = false;
    }
  });
});

