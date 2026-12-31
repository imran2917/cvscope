const signupForm = document.getElementById("signup-form");
if (signupForm) {
    signupForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const name = document.getElementById("name").value.trim();
        const username = document.getElementById("username").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirm-password").value;

        if (password !== confirmPassword) {
            alert("Passwords do not match!");
            return;
        }

        try {
            await apiRequest("/user/register", {
                method: "POST",
                body: JSON.stringify({ name, username, email, password }),
            });
            alert("Account created successfully!");
            window.location.href = "login.html";
        } catch (error) {
            alert(error.message || "Registration failed!");
        }
    });
}

const loginForm = document.getElementById("login-form");
if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const username = document.getElementById("username").value.trim();
        const password = document.getElementById("password").value;

        try {
            const data = await apiRequest("/user/login", {
                method: "POST",
                body: JSON.stringify({ username, password }),
            });
            localStorage.setItem("access_token", data.token);
            localStorage.setItem("cvscope_username", username);
            window.location.href = "dashboard.html";
        } catch (error) {
            alert(error.message || "Login failed!");
        }
    });
}
