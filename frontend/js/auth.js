console.log("Auth.js loaded successfully");
const signupForm = document.getElementById("signup-form");

if (signupForm) {

    signupForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const name = document.getElementById("name").value;
        const username = document.getElementById("username").value;
        const email = document.getElementById("email").value;
        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirm-password").value;

        if (password !== confirmPassword) {
            alert("Passwords do not match!");
            return;
        }

        const response = await fetch("http://127.0.0.1:8000/user/register", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                name: name,
                username: username,
                email: email,
                password: password
            })

        });

        const data = await response.json();

        if (response.ok) {
            alert("Account created successfully!");
            window.location.href = "login.html";
        } else {
            alert(data.detail || "Registration failed!");
        }

    });

}


const loginForm = document.getElementById("login-form");
if(loginForm) {
    loginForm.addEventListener("submit", async function(event){
        event.preventDefault();

        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;

        const response = await fetch("http://127.0.0.1:8000/user/login",{
            method : "POST",

            headers : {
                "Content-Type" : "application/json"
            },
            body : JSON.stringify({
                username  : username,
                password : password
            })
        });
        const data = await response.json();
        if (response.ok ){
            console.log("Login Response: ", data);
            localStorage.setItem("access_token", data.token);
            console.log("Access Token Stored: ", localStorage.getItem("access_token"));
            window.location.href = "dashboard.html";
        }else{
            alert(data.detail || "Login failed!");
        }
    });
}