// WHY BANK - Banking services frontend
const bankingToken = () => localStorage.getItem("access_token");

async function bankingRequest(path, options = {}) {
    const token = bankingToken();
    if (!token) {
        window.location.href = "/login";
        throw new Error("Please log in.");
    }

    const headers = {
        "Authorization": `Bearer ${token}`,
        ...(options.headers || {})
    };

    if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, { ...options, headers });

    if (response.status === 401) {
        localStorage.removeItem("access_token");
        window.location.href = "/login";
        throw new Error("Your session expired. Please log in again.");
    }

    if (!response.ok) {
        let detail = "Request failed.";
        try {
            const data = await response.json();
            detail = data.detail || data.message || detail;
        } catch (_) {}
        throw new Error(detail);
    }

    return response;
}

function showServiceMessage(message, success = true) {
    const target = document.getElementById("service-message");
    if (!target) return;
    target.textContent = message;
    target.style.color = success ? "#137333" : "#b42318";
}

function addCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = value == null ? "" : String(value);
    row.appendChild(cell);
    return cell;
}

function renderTransactionTable(container, transactions) {
    container.innerHTML = "";
    if (!transactions || transactions.length === 0) {
        container.textContent = "No transactions found.";
        return;
    }

    const table = document.createElement("table");
    table.className = "service-table";
    const head = document.createElement("tr");
    ["Transaction ID", "Description", "Amount (₹)", "Status", "Date"].forEach(v => addCell(head, v));
    table.appendChild(head);

    transactions.forEach(txn => {
        const row = document.createElement("tr");
        addCell(row, txn.transaction_id);
        addCell(row, txn.description);
        addCell(row, txn.amount);
        addCell(row, txn.status);
        addCell(row, txn.created_at);
        table.appendChild(row);
    });
    container.appendChild(table);
}

async function loadAccounts() {
    const container = document.getElementById("accounts-list");
    if (!container) return;
    try {
        const response = await bankingRequest("/accounts/my-accounts");
        const data = await response.json();
        container.innerHTML = "";
        if (!data.accounts || data.accounts.length === 0) {
            container.textContent = "No accounts found. Create an account to begin.";
            return;
        }

        data.accounts.forEach(account => {
            const card = document.createElement("div");
            card.className = "account-row";
            const details = document.createElement("div");
            details.textContent = `${account.account_type} | ${account.account_number} | ₹${Number(account.balance).toFixed(2)} | ${account.status}`;
            const balanceButton = document.createElement("button");
            balanceButton.type = "button";
            balanceButton.textContent = "Refresh Balance";
            balanceButton.addEventListener("click", async () => {
                try {
                    const result = await bankingRequest(`/accounts/${account.account_number}/balance`);
                    const balance = await result.json();
                    details.textContent = `${account.account_type} | ${balance.account_number} | ₹${Number(balance.available_balance).toFixed(2)} | ${account.status}`;
                } catch (error) {
                    showServiceMessage(error.message, false);
                }
            });
            card.append(details, balanceButton);
            container.appendChild(card);
        });
    } catch (error) {
        container.textContent = error.message;
    }
}

async function loadBeneficiaries() {
    const container = document.getElementById("beneficiaries-list");
    if (!container) return;
    try {
        const response = await bankingRequest("/beneficiaries/");
        const data = await response.json();
        container.innerHTML = "";
        if (!data.beneficiaries || data.beneficiaries.length === 0) {
            container.textContent = "No beneficiaries saved.";
            return;
        }

        data.beneficiaries.forEach(item => {
            const row = document.createElement("div");
            row.className = "account-row";
            const label = document.createElement("span");
            label.textContent = `${item.nickname} — ${item.account_number}`;
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "danger-button";
            remove.textContent = "Delete";
            remove.addEventListener("click", async () => {
                if (!window.confirm(`Delete beneficiary ${item.nickname}?`)) return;
                try {
                    const result = await bankingRequest(`/beneficiaries/${item.account_number}`, { method: "DELETE" });
                    const body = await result.json();
                    showServiceMessage(body.message || "Beneficiary deleted.");
                    await loadBeneficiaries();
                } catch (error) {
                    showServiceMessage(error.message, false);
                }
            });
            row.append(label, remove);
            container.appendChild(row);
        });
    } catch (error) {
        container.textContent = error.message;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    if (!document.getElementById("service-content") && !document.querySelector(".service-content")) return;

    loadAccounts();
    loadBeneficiaries();

    const createAccountForm = document.getElementById("create-account-form");
    createAccountForm?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/accounts/create", {
                method: "POST",
                body: JSON.stringify({ account_type: document.getElementById("account-type").value })
            });
            const data = await response.json();
            showServiceMessage(`Account created: ${data.account.account_number}`);
            await loadAccounts();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("demo-fund-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/demo/fund-account", {
                method: "POST",
                body: JSON.stringify({
                    account_number: document.getElementById("demo-account").value.trim(),
                    amount: Number(document.getElementById("demo-amount").value)
                })
            });
            const data = await response.json();
            showServiceMessage(`${data.message} New balance: ₹${data.available_balance}. ${data.notice}`);
            await loadAccounts();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("service-transfer-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/transactions/transfer", {
                method: "POST",
                body: JSON.stringify({
                    receiver_account: document.getElementById("service-receiver-account").value.trim(),
                    amount: Number(document.getElementById("service-transfer-amount").value),
                    pin: document.getElementById("service-transfer-pin").value,
                    description: document.getElementById("service-transfer-description").value.trim() || "Bank transfer"
                })
            });
            const data = await response.json();
            showServiceMessage(`Transfer successful. Transaction ID: ${data.transaction.transaction_id}`);
            event.target.reset();
            await loadAccounts();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("add-beneficiary-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/beneficiaries/add", {
                method: "POST",
                body: JSON.stringify({
                    account_number: document.getElementById("beneficiary-account").value.trim(),
                    nickname: document.getElementById("beneficiary-nickname").value.trim()
                })
            });
            const data = await response.json();
            showServiceMessage(data.message || "Beneficiary added.");
            event.target.reset();
            await loadBeneficiaries();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("generate-qr-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        const area = document.getElementById("qr-image-area");
        try {
            const response = await bankingRequest("/qr-payment/generate", {
                method: "POST",
                body: JSON.stringify({ account_number: document.getElementById("qr-own-account").value.trim() })
            });
            const blob = await response.blob();
            const imageUrl = URL.createObjectURL(blob);
            area.innerHTML = "";
            const image = document.createElement("img");
            image.src = imageUrl;
            image.alt = "Your WHY BANK QR code";
            image.className = "qr-image";
            area.appendChild(image);
            const payload = document.createElement("p");
            payload.textContent = `QR data: WHYBANK|ACCOUNT:${document.getElementById("qr-own-account").value.trim()}`;
            area.appendChild(payload);
            showServiceMessage("QR code generated.");
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("qr-pay-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/qr-payment/pay", {
                method: "POST",
                body: JSON.stringify({
                    sender_account_number: document.getElementById("qr-sender-account").value.trim(),
                    qr_data: document.getElementById("qr-data").value.trim(),
                    amount: Number(document.getElementById("qr-amount").value),
                    pin: document.getElementById("qr-pin").value
                })
            });
            const data = await response.json();
            showServiceMessage(`QR payment successful. Transaction ID: ${data.transaction.transaction_id}`);
            event.target.reset();
            await loadAccounts();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    let latestStatementRequest = null;
    document.getElementById("statement-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        latestStatementRequest = {
            start_date: document.getElementById("statement-start").value,
            end_date: document.getElementById("statement-end").value
        };
        try {
            const response = await bankingRequest("/statements/generate", {
                method: "POST",
                body: JSON.stringify(latestStatementRequest)
            });
            const data = await response.json();
            const area = document.getElementById("statement-results");
            renderTransactionTable(area, data.transactions);
            showServiceMessage(`Statement generated: ${data.total_transactions} transactions.`);
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("download-statement")?.addEventListener("click", async () => {
        if (!latestStatementRequest) {
            showServiceMessage("Generate a statement first by selecting a date range.", false);
            return;
        }
        try {
            const response = await bankingRequest("/statements/download-pdf", {
                method: "POST",
                body: JSON.stringify(latestStatementRequest)
            });
            const blob = await response.blob();
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = "why_bank_statement.pdf";
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);
            showServiceMessage("PDF statement downloaded.");
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("load-history")?.addEventListener("click", async () => {
        try {
            const response = await bankingRequest("/transactions/history");
            const data = await response.json();
            renderTransactionTable(document.getElementById("transactions-results"), data.transactions);
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("load-mini")?.addEventListener("click", async () => {
        try {
            const response = await bankingRequest("/transactions/mini-statement");
            const data = await response.json();
            renderTransactionTable(document.getElementById("transactions-results"), data.transactions);
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("set-pin-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/pin/set", {
                method: "POST",
                body: JSON.stringify({ pin: document.getElementById("new-pin").value })
            });
            const data = await response.json();
            showServiceMessage(data.message);
            event.target.reset();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("reset-pin-form")?.addEventListener("submit", async event => {
        event.preventDefault();
        try {
            const response = await bankingRequest("/pin/reset", {
                method: "POST",
                body: JSON.stringify({
                    password: document.getElementById("pin-login-password").value,
                    new_pin: document.getElementById("reset-new-pin").value
                })
            });
            const data = await response.json();
            showServiceMessage(data.message);
            event.target.reset();
        } catch (error) { showServiceMessage(error.message, false); }
    });

    document.getElementById("load-profile")?.addEventListener("click", async () => {
        try {
            const response = await bankingRequest("/customer/profile");
            const data = await response.json();
            const area = document.getElementById("profile-results");
            area.innerHTML = "";
            ["full_name", "customer_id", "email"].forEach(key => {
                const p = document.createElement("p");
                p.textContent = `${key.replace("_", " ")}: ${data[key]}`;
                area.appendChild(p);
            });
        } catch (error) { showServiceMessage(error.message, false); }
    });
});
