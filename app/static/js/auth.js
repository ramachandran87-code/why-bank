
// WHY BANK - Frontend Authentication

const API_URL = window.location.origin;


// Customer Registration
const registerForm = document.getElementById("register-form");

if (registerForm) {
    registerForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const message = document.getElementById("register-message");
        const button = document.getElementById("register-button");

        const customerData = {
            full_name: document.getElementById("register-name").value.trim(),
            email: document.getElementById("register-email").value.trim(),
            password: document.getElementById("register-password").value
        };

        button.disabled = true;
        button.textContent = "Creating account...";
        message.textContent = "";

        try {
            const response = await fetch(`${API_URL}/auth/register`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(customerData)
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Registration failed");
            }

            message.style.color = "green";
            message.textContent =
                "Registration successful! Redirecting to login...";

            registerForm.reset();

            setTimeout(() => {
                window.location.href = "/login";
            }, 1500);

        } catch (error) {
            message.style.color = "red";
            message.textContent = error.message;

        } finally {
            button.disabled = false;
            button.textContent = "Create My Account";
        }
    });
}


// Customer Login
const loginForm = document.getElementById("login-form");

if (loginForm) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const message = document.getElementById("login-message");
        const button = document.getElementById("login-button");

        const loginData = {
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-password").value
        };

        button.disabled = true;
        button.textContent = "Logging in...";
        message.textContent = "";

        try {
            const response = await fetch(`${API_URL}/auth/login`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(loginData)
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Login failed");
            }

            localStorage.setItem("access_token", data.access_token);

            message.style.color = "green";
            message.textContent = "Login successful! Opening dashboard...";

            setTimeout(() => {
                window.location.href = "/dashboard-ui";
            }, 800);

        } catch (error) {
            message.style.color = "red";
            message.textContent = error.message;

        } finally {
            button.disabled = false;
            button.textContent = "Login to Account";
        }
    });
}
