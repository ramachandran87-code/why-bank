
const transferForm = document.getElementById("transfer-form");

if (transferForm) {
    transferForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const token = localStorage.getItem("access_token");
        const message = document.getElementById("transfer-message");
        const button = document.getElementById("transfer-button");

        if (!token) {
            window.location.href = "/login";
            return;
        }

        const transferData = {
            receiver_account: document.getElementById("receiver-account").value.trim(),
            amount: Number(document.getElementById("transfer-amount").value),
            pin: document.getElementById("transfer-pin").value,
            description: "Bank transfer"
        };

        button.disabled = true;
        button.textContent = "Processing...";
        message.textContent = "";

        try {
            const response = await fetch("/transactions/transfer", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify(transferData)
            });

            const data = await response.json();

            if (response.status === 401) {
                localStorage.removeItem("access_token");
                window.location.href = "/login";
                return;
            }

            if (!response.ok) {
                throw new Error(data.detail || "Transfer failed");
            }

            message.style.color = "green";
            message.textContent =
                `Transfer successful! Transaction ID: ${data.transaction.transaction_id}`;

            transferForm.reset();

        } catch (error) {
            message.style.color = "red";
            message.textContent = error.message;

        } finally {
            button.disabled = false;
            button.textContent = "Transfer Money";
        }
    });
}
