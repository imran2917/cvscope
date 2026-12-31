const API_BASE_URL = "http://127.0.0.1:8000";

function getAuthToken() {
    return localStorage.getItem("access_token");
}

function getAuthHeaders(includeJson = false) {
    const headers = {};
    const token = getAuthToken();

    if (token) {
        headers["Authorization"] = `jwt ${token}`;
    }
    if (includeJson) {
        headers["Content-Type"] = "application/json";
    }
    return headers;
}

async function apiRequest(endpoint, options = {}) {
    const isFormData = options.body instanceof FormData;
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: options.method || "GET",
        headers: getAuthHeaders(Boolean(options.body) && !isFormData),
        body: options.body,
    });

    let data = null;
    try {
        data = await response.json();
    } catch {
        data = null;
    }

    if (!response.ok) {
        throw new Error(data?.detail || "Something went wrong");
    }

    return data;
}

// Apply saved theme immediately so pages don't flash light/dark.
function applyTheme(theme) {
    const activeTheme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", activeTheme);

    const toggleBtn = document.getElementById("theme-toggle-button");
    if (toggleBtn) {
        const icon = toggleBtn.querySelector(".theme-icon");
        const label = toggleBtn.querySelector(".theme-label");
        if (icon) icon.textContent = activeTheme === "dark" ? "☀" : "☾";
        if (label) label.textContent = activeTheme === "dark" ? "Light" : "Dark";
    }
}

applyTheme(localStorage.getItem("cvscope_theme") || "light");

// Keep sidebar/header user name, avatar initial, theme toggle, and logout working on every workspace page.
function initWorkspaceUser() {
    applyTheme(localStorage.getItem("cvscope_theme") || "light");

    const toggleBtn = document.getElementById("theme-toggle-button");
    toggleBtn?.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
        const next = current === "dark" ? "light" : "dark";
        localStorage.setItem("cvscope_theme", next);
        applyTheme(next);
    });

    const username = localStorage.getItem("cvscope_username");

    if (username) {
        const initial = username.charAt(0).toUpperCase();

        document.querySelectorAll(".sidebar-profile .profile-info h4").forEach((el) => {
            el.textContent = username;
        });
        document.querySelectorAll(".sidebar-profile .profile-avatar").forEach((el) => {
            el.textContent = initial;
        });
    }

    document.querySelectorAll(".logout-link").forEach((link) => {
        link.addEventListener("click", (event) => {
            event.preventDefault();
            localStorage.removeItem("access_token");
            localStorage.removeItem("cvscope_username");
            window.location.href = "login.html";
        });
    });
}

document.addEventListener("DOMContentLoaded", initWorkspaceUser);
