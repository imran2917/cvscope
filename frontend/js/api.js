
const API_BASE_URL = "http://127.0.0.1:8000";

async function apiRequest(endpoint, options = {}) {

    const url = API_BASE_URL + endpoint;

    const token = localStorage.getItem("access_token");

    const headers = {};

    if (token) {
        headers["Authorization"] = "jwt " + token;
    }

    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }
    console.log("API Request:", url, options);
    const response = await fetch(url, {
        method: options.method || "GET",
        headers: headers,
        body: options.body
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Something went wrong");
    }

    return data;
}
