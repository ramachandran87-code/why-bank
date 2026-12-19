
async function loadDashboard() {
    const token = localStorage.getItem("access_token");

    const transactionList = document.getElementById("transaction-list");

    if (!token) {
        window.location.href = "/login";
        return;
    }

    try {
        const response = await fetch("/dashboard/", {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "/login";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load dashboard.");
        }

        const data = await response.json();

        document.getElementById("customer-name").textContent =
            data.customer_name;

        document.getElementById("customer-id").textContent =
            data.customer_id;

        document.getElementById("total-balance").textContent =
            "₹" + Number(data.total_balance).toFixed(2);

        document.getElementById("total-accounts").textContent =
            data.total_accounts;

        document.getElementById("total-beneficiaries").textContent =
            data.total_beneficiaries;

        transactionList.innerHTML = "";

        if (data.recent_transactions.length === 0) {
            transactionList.textContent = "No transactions available.";
            return;
        }

        data.recent_transactions.forEach(txn => {
            const item = document.createElement("div");
            item.className = "transaction-item";

            const description = document.createElement("span");
            description.textContent = txn.description;

            const amount = document.createElement("span");
            amount.textContent = "₹" + Number(txn.amount).toFixed(2);

            const status = document.createElement("span");
            status.textContent = txn.status;

            item.append(description, amount, status);
            transactionList.appendChild(item);
        });

    } catch (error) {
        transactionList.textContent = error.message;
    }
}

document.addEventListener("DOMContentLoaded", loadDashboard);

function showMessage(feature) {
    alert(feature + " feature will be available soon!");
}
