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

  const form = document.getElementById("upload-form");
  const messageEl = document.getElementById("upload-message");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    messageEl.textContent = "";
    messageEl.className = "message";

    const title = document.getElementById("doc-title").value.trim();
    const fileInput = document.getElementById("doc-file");
    const file = fileInput.files[0];

    if (!title || !file) {
      messageEl.textContent = "Title and file are required.";
      messageEl.className = "message error";
      return;
    }

    const formData = new FormData();
    formData.append("title", title);
    formData.append("file_path", file);

    const submitBtn = form.querySelector("button[type=submit]");
    submitBtn.disabled = true;

    try {
      const res = await apiFetch("/documents/upload/", {
        method: "POST",
        body: formData,
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        const detail =
          data.detail ||
          Object.values(data).flat().join(" ") ||
          "Upload failed.";
        messageEl.textContent = detail;
        messageEl.className = "message error";
      } else {
        messageEl.textContent =
          "Document uploaded successfully. It will be processed shortly.";
        messageEl.className = "message success";
        form.reset();
      }
    } catch (err) {
      messageEl.textContent = "Network error while uploading.";
      messageEl.className = "message error";
    } finally {
      submitBtn.disabled = false;
    }
  });
});

