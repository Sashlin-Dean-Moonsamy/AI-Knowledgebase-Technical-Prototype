// Shared helpers for API communication and auth state

const API_BASE_URL =
  window.location.hostname === "localhost"
    ? "http://localhost:8000/api"
    : "/api";

function getStoredTokens() {
  try {
    const access = localStorage.getItem("access_token");
    const refresh = localStorage.getItem("refresh_token");
    return { access, refresh };
  } catch {
    return { access: null, refresh: null };
  }
}

function storeTokens(access, refresh) {
  try {
    if (access) localStorage.setItem("access_token", access);
    if (refresh) localStorage.setItem("refresh_token", refresh);
  } catch {
    // ignore
  }
}

function clearTokens() {
  try {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  } catch {
    // ignore
  }
}

async function refreshAccessToken() {
  const { refresh } = getStoredTokens();
  if (!refresh) return null;
  const res = await fetch(`${API_BASE_URL}/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!res.ok) {
    clearTokens();
    return null;
  }
  const data = await res.json();
  if (data.access) {
    storeTokens(data.access, refresh);
    return data.access;
  }
  return null;
}

export async function apiFetch(input, options = {}) {
  const { access } = getStoredTokens();
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (access) {
    headers.set("Authorization", `Bearer ${access}`);
  }

  let response = await fetch(`${API_BASE_URL}${input}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      headers.set("Authorization", `Bearer ${newAccess}`);
      response = await fetch(`${API_BASE_URL}${input}`, {
        ...options,
        headers,
      });
    }
  }

  return response;
}

export function requireAuth() {
  const { access } = getStoredTokens();
  if (!access) {
    window.location.href = "login.html";
  }
}

export function attachLogoutHandler() {
  const logoutBtn = document.getElementById("logout-btn");
  if (!logoutBtn) return;
  logoutBtn.addEventListener("click", () => {
    clearTokens();
    window.location.href = "login.html";
  });
}

export function showUserIndicator() {
  const el = document.getElementById("user-indicator");
  if (!el) return;
  const { access } = getStoredTokens();
  el.textContent = access ? "Authenticated" : "Not signed in";
}

export { API_BASE_URL, storeTokens, clearTokens, getStoredTokens };

