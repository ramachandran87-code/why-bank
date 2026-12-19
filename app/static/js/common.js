// Shared WHY BANK navigation behavior
document.addEventListener("DOMContentLoaded", () => {
    const logoutLink = document.getElementById("logout-link");
    if (logoutLink) {
        logoutLink.addEventListener("click", event => {
            event.preventDefault();
            localStorage.removeItem("access_token");
            window.location.href = "/login";
        });
    }
});
