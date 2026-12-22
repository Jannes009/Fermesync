(() => {
    const state = {
        delivery: null,
        taxRate: 15,
        preview: null,
        selectedLineIds: new Set(),
        expandedProducts: new Set(),
        busy: false,
        commissionsManuallyEdited: false,
        deductionsManuallyEdited: false,
        agentConfirmed: false,
        unitsConfirmed: false,
    };

    const currency = new Intl.NumberFormat("en-ZA", {
        style: "currency",
        currency: "ZAR",
    });

    function cents(value) {
        const number = Number(value);
        return Number.isFinite(number) ? Math.round(number * 100) : 0;
    }

    function formatMoney(value) {
        return currency.format((cents(value) / 100));
    }

    function formatQuantity(value) {
        return new Intl.NumberFormat("en-ZA", { maximumFractionDigits: 4 }).format(Number(value) || 0);
    }

    function setStatus(text) {
        document.getElementById("workflow-status").textContent = text;
    }

    function setBusy(busy) {
        state.busy = busy;
        document.getElementById("submit-order").disabled = busy;
        document.getElementById("submit-order").textContent = busy ? "Creating Sales Order..." : "Create Evolution Sales Order";
    }

    function hasInvalidDefaultTaxType() {
        const taxTypeId = state.delivery?.iDefTaxTypeID;
        return taxTypeId === null || taxTypeId === undefined || Number(taxTypeId) !== 0;
    }

    async function loadDeliveryNotes() {
        const response = await fetch("/market/api/open-delivery-notes");
        const notes = await response.json();
        const datalist = document.getElementById("delivery-note-options");
        datalist.innerHTML = "";
        if (!response.ok || !Array.isArray(notes)) return;
        notes.forEach(note => {
            const option = document.createElement("option");
            option.value = note.DelNoteNo;
            option.textContent = `${note.DelNoteNo} - ${note.AgentName || ""}`;
            datalist.appendChild(option);
        });
    }

    async function loadDeliveryNote() {
        const noteNumber = document.getElementById("delivery-note-number").value.trim();
        if (!noteNumber) return;
        setStatus("Loading delivery note");
        const response = await fetch("/market/get_delivery_note_lines", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ note_number: noteNumber }),
        });
        const data = await response.json();
        if (!response.ok) {
            state.delivery = null;
            state.selectedLineIds.clear();
            document.getElementById("sales-lines").innerHTML = `<div class="invoice-empty">${data.error || "Delivery note could not be loaded."}</div>`;
            updateTotals();
            updateSelectAllState();
            setStatus("Error");
            return;
        }
        state.delivery = data;
        state.selectedLineIds.clear();
        state.expandedProducts.clear();
        state.commissionsManuallyEdited = false;
        state.deductionsManuallyEdited = false;
        state.agentConfirmed = false;
        state.unitsConfirmed = false;
        renderDeliveryNote(data);
        setStatus("Editing order");
        updateExternalOrderNumber();
        await updateTaxRate();
        updateTotals();
    }

    function renderDeliveryNote(data) {
        const summary = document.getElementById("delivery-note-summary");
        summary.hidden = false;
        summary.innerHTML = `
            <div class="delivery-note-confirmation">
                <span><strong>Agent:</strong> ${escapeHtml(data.market_id || "")}</span>
                <label><input id="confirm-agent" type="checkbox" ${state.agentConfirmed ? "checked" : ""}> Confirm agent</label>
            </div>
            <div class="delivery-note-confirmation">
                <span><strong>Production units:</strong> ${escapeHtml((data.production_units || []).join(", ") || "None")}</span>
                <label><input id="confirm-units" type="checkbox" ${state.unitsConfirmed ? "checked" : ""}> Confirm production units</label>
            </div>
            ${hasInvalidDefaultTaxType() ? `<div class="preview-warning" role="alert">The market agent's default tax type must be 0 to create a Sales Order (current value: ${escapeHtml(data.iDefTaxTypeID ?? "unknown")}).</div>` : ""}
        `;
        document.getElementById("confirm-agent").addEventListener("change", event => {
            state.agentConfirmed = event.target.checked;
        });
        document.getElementById("confirm-units").addEventListener("change", event => {
            state.unitsConfirmed = event.target.checked;
        });

        const container = document.getElementById("sales-lines");
        container.innerHTML = "";
        const tableWrap = document.createElement("div");
        tableWrap.className = "sales-table-scroll";
        const table = document.createElement("table");
        table.className = "sales-selection-table";
        table.innerHTML = `
            <thead>
                <tr>
                    <th scope="col">Select</th>
                    <th scope="col">Product / Stock item</th>
                    <th scope="col">Production unit</th>
                    <th scope="col">Transactions</th>
                    <th scope="col">Total quantity</th>
                    <th scope="col">Total amount</th>
                    <th scope="col"><span class="visually-hidden">Expand transactions</span></th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
        const tbody = table.querySelector("tbody");

        (data.lines || []).forEach((line, index) => {
            const salesLines = [...(line.sales_lines || [])].sort((left, right) => {
                const leftDate = String(left.date || "9999");
                const rightDate = String(right.date || "9999");
                return leftDate.localeCompare(rightDate);
            });
            const availableChildren = salesLines.filter(child => !child.assigned);
            const allChecked = availableChildren.length > 0 && availableChildren.every(child => state.selectedLineIds.has(String(child.sales_line_id)));
            const someChecked = availableChildren.some(child => state.selectedLineIds.has(String(child.sales_line_id)));
            const expanded = state.expandedProducts.has(index);
            const productQuantity = salesLines.reduce((total, child) => total + Number(child.quantity || 0), 0);
            const productAmount = salesLines.reduce((total, child) => total + Number(child.amount || 0), 0);
            const selectedCount = availableChildren.filter(child => state.selectedLineIds.has(String(child.sales_line_id))).length;

            const productRow = document.createElement("tr");
            productRow.className = "product-row";
            productRow.innerHTML = `
                <td><input class="product-checkbox" type="checkbox" aria-label="Select all available sales for ${escapeHtml(line.stock || "product")}" ${allChecked ? "checked" : ""} ${availableChildren.length ? "" : "disabled"}></td>
                <th scope="row"><strong>${escapeHtml(line.stock || "")}</strong></th>
                <td>${escapeHtml(line.prod_unit || "—")}</td>
                <td><strong>${salesLines.length}</strong><small>${selectedCount} selected</small></td>
                <td>${formatQuantity(productQuantity)}</td>
                <td>${formatMoney(productAmount)}</td>
                <td><button class="sales-expand" type="button" aria-label="${expanded ? "Collapse" : "Expand"} transactions for ${escapeHtml(line.stock || "product")}" aria-expanded="${expanded}" aria-controls="sales-transactions-${index}" ${salesLines.length ? "" : "disabled"}><span aria-hidden="true"></span></button></td>
            `;
            tbody.appendChild(productRow);

            const detailRow = document.createElement("tr");
            detailRow.className = "product-transactions-row";
            detailRow.hidden = !expanded;
            detailRow.innerHTML = `
                <td colspan="7">
                    <div class="transaction-table-scroll">
                        <table class="transaction-table" id="sales-transactions-${index}">
                            <thead>
                                <tr>
                                    <th scope="col">Select</th>
                                    <th scope="col">Sale date</th>
                                    <th scope="col">Quantity<small>Units sold</small></th>
                                    <th scope="col">Unit price<small>Before discount</small></th>
                                    <th scope="col">Discount<small>Amount applied</small></th>
                                    <th scope="col">Line amount<small>After discount</small></th>
                                </tr>
                            </thead>
                            <tbody></tbody>
                        </table>
                    </div>
                </td>
            `;
            tbody.appendChild(detailRow);

            const lineCheckbox = productRow.querySelector(".product-checkbox");
            lineCheckbox.indeterminate = someChecked && !allChecked;
            lineCheckbox.addEventListener("change", () => {
                availableChildren.forEach(child => {
                    const id = String(child.sales_line_id);
                    lineCheckbox.checked ? state.selectedLineIds.add(id) : state.selectedLineIds.delete(id);
                });
                lineCheckbox.indeterminate = false;
                renderDeliveryNote(state.delivery);
                updateTotals();
            });

            const expandButton = productRow.querySelector(".sales-expand");
            expandButton.addEventListener("click", () => {
                detailRow.hidden = !detailRow.hidden;
                detailRow.hidden ? state.expandedProducts.delete(index) : state.expandedProducts.add(index);
                expandButton.setAttribute("aria-expanded", String(!detailRow.hidden));
                expandButton.setAttribute("aria-label", `${detailRow.hidden ? "Expand" : "Collapse"} transactions for ${line.stock || "product"}`);
            });

            const childTbody = detailRow.querySelector("tbody");
            salesLines.forEach(child => {
                const childRow = document.createElement("tr");
                const assigned = Boolean(child.assigned);
                childRow.className = `sales-child${assigned ? " assigned" : ""}`;
                const id = String(child.sales_line_id);
                childRow.innerHTML = `
                    <td><input type="checkbox" class="sales-line-checkbox" aria-label="Select sale dated ${escapeHtml(child.date ? String(child.date).substring(0, 10) : "")}" data-line-id="${id}" ${assigned ? "disabled" : ""} ${state.selectedLineIds.has(id) ? "checked" : ""}></td>
                    <td>${escapeHtml(child.date ? String(child.date).substring(0, 10) : "")}${assigned ? `<small class="assigned-label">Assigned: ${escapeHtml(child.sales_order_no || "")}</small>` : ""}</td>
                    <td>${escapeHtml(formatQuantity(child.quantity))}</td>
                    <td>${formatMoney(child.price || 0)}</td>
                    <td>${formatMoney(child.discount_amount || 0)}${Number(child.discount || 0) ? `<small>${escapeHtml(child.discount)}% rate</small>` : ""}</td>
                    <td>${formatMoney(child.amount || 0)}</td>
                `;
                childTbody.appendChild(childRow);
                childRow.querySelector(".sales-line-checkbox").addEventListener("change", event => {
                    event.target.checked ? state.selectedLineIds.add(id) : state.selectedLineIds.delete(id);
                    renderDeliveryNote(state.delivery);
                    updateTotals();
                });
            });
        });

        tableWrap.appendChild(table);
        container.appendChild(tableWrap);
        updateSelectAllState();
    }

    function updateSelectAllState() {
        const selectAll = document.getElementById("select-all-lines");
        if (!state.delivery) {
            selectAll.checked = false;
            selectAll.indeterminate = false;
            return;
        }
        const available = (state.delivery.lines || []).flatMap(line => (line.sales_lines || []).filter(child => !child.assigned));
        const selectedCount = available.filter(child => state.selectedLineIds.has(String(child.sales_line_id))).length;
        selectAll.checked = available.length > 0 && selectedCount === available.length;
        selectAll.indeterminate = selectedCount > 0 && selectedCount < available.length;
    }

    function updateTotals() {
        if (!state.delivery) {
            document.getElementById("selected-transactions").textContent = "0";
            document.getElementById("selected-quantity").textContent = "0";
            document.getElementById("selected-amount").textContent = formatMoney(0);
            document.getElementById("sales-quantity").textContent = "0";
            document.getElementById("sales-amount").textContent = formatMoney(0);
            document.getElementById("agent-comm-excl").value = "0.00";
            document.getElementById("agent-comm-incl").value = "0.00";
            document.getElementById("market-comm-excl").value = "0.00";
            document.getElementById("market-comm-incl").value = "0.00";
            document.getElementById("other-costs-excl").value = "0.00";
            document.getElementById("other-costs-incl").value = "0.00";
            document.getElementById("total-deductions").value = "0.00";
            document.getElementById("nett-amount").textContent = formatMoney(0);
            document.getElementById("confirm-amounts").checked = false;
            return;
        }
        let quantity = 0;
        let amount = 0;
        let transactionCount = 0;
        state.delivery.lines.forEach(line => {
            (line.sales_lines || []).forEach(child => {
                if (state.selectedLineIds.has(String(child.sales_line_id))) {
                    transactionCount += 1;
                    quantity += Number(child.quantity || 0);
                    amount += Number(child.amount || 0);
                }
            });
        });
        document.getElementById("selected-transactions").textContent = String(transactionCount);
        document.getElementById("selected-quantity").textContent = formatQuantity(quantity);
        document.getElementById("selected-amount").textContent = formatMoney(amount);
        if (!state.commissionsManuallyEdited) {
            const agentExcl = amount * (Number(state.delivery.agent_comm || 0) / 100);
            const marketExcl = amount * (Number(state.delivery.market_comm || 0) / 100);
            document.getElementById("agent-comm-excl").value = agentExcl.toFixed(2);
            document.getElementById("market-comm-excl").value = marketExcl.toFixed(2);
        }
        const amountCents = cents(amount);
        const taxMultiplier = 100 + Number(state.taxRate || 0);
        const agentExclCents = Number(document.getElementById("agent-comm-excl").value || 0) * 100;
        const marketExclCents = Number(document.getElementById("market-comm-excl").value || 0) * 100;

        document.getElementById("sales-quantity").textContent = formatQuantity(quantity);
        document.getElementById("sales-amount").textContent = formatMoney(amountCents / 100);

        const agentIncl = agentExclCents * taxMultiplier / 100;
        const marketIncl = marketExclCents * taxMultiplier / 100;
        document.getElementById("agent-comm-incl").value = (agentIncl / 100).toFixed(2);
        document.getElementById("market-comm-incl").value = (marketIncl / 100).toFixed(2);
        if (!state.commissionsManuallyEdited && !state.deductionsManuallyEdited) {
            document.getElementById("total-deductions").value = ((agentIncl + marketIncl) / 100).toFixed(2);
        }

        const totalDedIncl = cents(document.getElementById("total-deductions").value || 0);
        const otherIncl = totalDedIncl - Math.round(agentIncl) - Math.round(marketIncl);
        document.getElementById("other-costs-incl").value = (otherIncl / 100).toFixed(2);
        const otherExclCents = Math.round(otherIncl * 100 / taxMultiplier);
        document.getElementById("other-costs-excl").value = (otherExclCents / 100).toFixed(2);
        const nettCents = amountCents - totalDedIncl;
        document.getElementById("nett-amount").textContent = formatMoney(nettCents / 100);
        document.getElementById("confirm-amounts").checked = false;
    }

    async function updateTaxRate() {
        const date = document.getElementById("invoice-date").value;
        if (!date) return;
        try {
            const response = await fetch(`/market/get-tax-rate?date=${encodeURIComponent(date)}`);
            const data = await response.json();
            if (response.ok && data.tax_rate !== undefined) state.taxRate = Number(data.tax_rate);
        } catch (_) {}
    }

    function updateExternalOrderNumber() {
        const note = document.getElementById("delivery-note-number").value.trim();
        const invoice = document.getElementById("invoice-number").value.trim();
        document.getElementById("external-order-number").value = note && invoice ? `${note}-${invoice}` : "";
    }

    function escapeHtml(value) {
        return String(value)
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;");
    }

    async function submitOrder() {
        if (state.busy) return;
        if (!state.delivery || state.selectedLineIds.size === 0) {
            alert("Select at least one available sales transaction.");
            return;
        }
        if (hasInvalidDefaultTaxType()) {
            alert("The market agent's iDefTaxTypeID must be 0 to create a Sales Order.");
            return;
        }
        if (!document.getElementById("confirm-agent").checked || !document.getElementById("confirm-units").checked || !document.getElementById("confirm-amounts").checked) {
            alert("Confirm the market agent, production units, and invoice amounts before creating the order.");
            return;
        }
        const date = document.getElementById("invoice-date").value;
        const invoiceNo = document.getElementById("invoice-number").value.trim();
        if (!date || !invoiceNo) {
            alert("Enter the invoice date and invoice/reference number.");
            return;
        }

        setBusy(true);
        setStatus("Saving order");
        try {
            const tickedLines = (state.delivery.lines || [])
                .flatMap(line => line.sales_lines || [])
                .filter(line => state.selectedLineIds.has(String(line.sales_line_id)))
                .map(line => ({
                    salesLineId: Number(line.sales_line_id),
                    discountAmount: String(line.discount_amount ?? 0),
                }));
            const response = await fetch("/market/submit_invoice", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    InvoiceDate: date,
                    InvoiceNo: invoiceNo,
                    InvoiceDelNoteNo: state.delivery.note_number,
                    InvoiceTotalDeducted: document.getElementById("total-deductions").value,
                    InvoiceMarketCommIncl: document.getElementById("market-comm-incl").value,
                    InvoiceAgentCommIncl: document.getElementById("agent-comm-incl").value,
                    InvoiceOtherCostsIncl: document.getElementById("other-costs-incl").value,
                    TaxRate: state.taxRate,
                    tickedLines,
                }),
            });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.error || "The Sales Order could not be created.");
            const previewUrl = new URL(data.redirect_url, window.location.origin);
            if (previewUrl.origin !== window.location.origin) throw new Error("The Sales Order preview URL is invalid.");
            window.location.assign(previewUrl.href);
        } catch (error) {
            setStatus("Error / recovery required");
            alert(error.message);
        } finally {
            setBusy(false);
        }
    }

    document.addEventListener("DOMContentLoaded", () => {
        document.getElementById("invoice-date").value = new Date().toISOString().substring(0, 10);
        loadDeliveryNotes();
        document.getElementById("delivery-note-number").addEventListener("change", loadDeliveryNote);
        document.getElementById("delivery-note-number").addEventListener("keydown", event => {
            if (event.key === "Enter") {
                event.preventDefault();
                loadDeliveryNote();
            }
        });
        document.getElementById("invoice-number").addEventListener("input", updateExternalOrderNumber);
        document.getElementById("invoice-date").addEventListener("change", async () => {
            await updateTaxRate();
            updateTotals();
        });
        document.getElementById("select-all-lines").addEventListener("change", event => {
            if (!state.delivery) return;
            (state.delivery.lines || []).forEach(line => {
                (line.sales_lines || []).forEach(child => {
                    if (!child.assigned) {
                        event.target.checked
                            ? state.selectedLineIds.add(String(child.sales_line_id))
                            : state.selectedLineIds.delete(String(child.sales_line_id));
                    }
                });
            });
            renderDeliveryNote(state.delivery);
            updateTotals();
        });
        ["total-deductions", "agent-comm-excl", "market-comm-excl"].forEach(id => {
            document.getElementById(id).addEventListener("input", () => {
                if (id === "total-deductions") {
                    state.deductionsManuallyEdited = true;
                } else {
                    state.commissionsManuallyEdited = true;
                }
                updateTotals();
            });
        });
        ["agent-comm-incl", "market-comm-incl"].forEach(id => {
            document.getElementById(id).addEventListener("input", () => {
                state.commissionsManuallyEdited = true;
                const taxMultiplier = 100 + Number(state.taxRate || 0);
                const inputId = id;
                const exclId = inputId === "agent-comm-incl" ? "agent-comm-excl" : "market-comm-excl";
                const inclCents = cents(document.getElementById(inputId).value || 0);
                document.getElementById(exclId).value = ((inclCents * 100 / taxMultiplier) / 100).toFixed(2);
                updateTotals();
            });
        });
        document.getElementById("submit-order").addEventListener("click", submitOrder);
    });
})();
