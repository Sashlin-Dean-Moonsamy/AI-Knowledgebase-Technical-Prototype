import { API_BASE_URL, storeTokens, clearTokens } from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("login-form");
  const messageEl = document.getElementById("login-message");
  const logoutBtn = document.getElementById("logout-btn");

  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearTokens();
      messageEl.textContent = "Session cleared.";
      messageEl.className = "message success";
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    messageEl.textContent = "";
    messageEl.className = "message";

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    if (!username || !password) {
      messageEl.textContent = "Username and password are required.";
      messageEl.className = "message error";
      return;
    }

    const submitBtn = form.querySelector("button[type=submit]");
    submitBtn.disabled = true;

    try {
      const res = await fetch(`${API_BASE_URL}/token/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        const detail = data.detail || "Invalid credentials.";
        messageEl.textContent = detail;
        messageEl.className = "message error";
      } else {
        const data = await res.json();
        storeTokens(data.access, data.refresh);
        messageEl.textContent = "Login successful. Redirecting…";
        messageEl.className = "message success";
        setTimeout(() => {
          window.location.href = "search.html";
        }, 600);
      }
    } catch (err) {
      messageEl.textContent = "Network error while logging in.";
      messageEl.className = "message error";
    } finally {
      submitBtn.disabled = false;
    }
  });
});

