import { API_BASE_URL } from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("register-form");
  const messageEl = document.getElementById("register-message");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    messageEl.textContent = "";
    messageEl.className = "message";

    const username = document.getElementById("reg-username").value.trim();
    const email = document.getElementById("reg-email").value.trim();
    const password = document.getElementById("reg-password").value;
    const password2 = document.getElementById("reg-password2").value;

    if (!username || !password || !password2) {
      messageEl.textContent = "Username and passwords are required.";
      messageEl.className = "message error";
      return;
    }
    if (password !== password2) {
      messageEl.textContent = "Passwords do not match.";
      messageEl.className = "message error";
      return;
    }

    const payload = { username, password, password2 };
    if (email) payload.email = email;

    const submitBtn = form.querySelector("button[type=submit]");
    submitBtn.disabled = true;

    try {
      // NOTE: This assumes you'll expose a compatible /api/register/ endpoint
      const res = await fetch(`${API_BASE_URL}/register/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        const detail =
          data.detail ||
          Object.values(data).flat().join(" ") ||
          "Registration failed.";
        messageEl.textContent = detail;
        messageEl.className = "message error";
      } else {
        messageEl.textContent =
          "Registration successful. You can now log in.";
        messageEl.className = "message success";
        setTimeout(() => {
          window.location.href = "login.html";
        }, 800);
      }
    } catch (err) {
      messageEl.textContent = "Network error while registering.";
      messageEl.className = "message error";
    } finally {
      submitBtn.disabled = false;
    }
  });
});

