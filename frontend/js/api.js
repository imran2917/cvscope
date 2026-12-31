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
