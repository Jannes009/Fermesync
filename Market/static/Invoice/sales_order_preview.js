document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("complete-sales-order");
    const status = document.getElementById("completion-status");
    if (!button || !status) return;

    button.addEventListener("click", async () => {
        if (button.disabled) return;
        const orderNumber = button.dataset.orderNumber;
        if (!orderNumber) {
            status.textContent = "The Sales Order number is missing. Reload the page or contact support.";
            return;
        }

        button.disabled = true;
        button.textContent = "Processing invoice...";
        status.textContent = "Completing the saved Evolution Sales Order...";
        try {
            const response = await fetch("/market/api/complete-sales-order", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ order_number: orderNumber }),
            });
            const data = await response.json();
            if (!response.ok || !data.success) {
                throw new Error(data.error || "The invoice could not be completed.");
            }

            status.textContent = `Invoice ${data.invoice_number} completed. Refreshing saved order status...`;
            window.location.reload();
        } catch (error) {
            status.textContent = error.message || "The invoice could not be completed.";
            button.disabled = false;
            button.textContent = "Complete / Process Invoice";
        }
    });
});
