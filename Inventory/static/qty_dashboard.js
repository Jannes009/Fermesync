document.addEventListener("DOMContentLoaded", () => {
    setDefaultPeriod();
    document.getElementById("qty-filters").addEventListener("submit", event => {
        event.preventDefault();
        loadWarehouseQuantities();
    });
    document.getElementById("qty-search").addEventListener("input", renderCurrentWarehouseQuantities);
    document.getElementById("qty-availability-filter").addEventListener("change", renderCurrentWarehouseQuantities);
    document.querySelectorAll(".qty-status-option input").forEach(input => {
        input.addEventListener("change", renderCurrentWarehouseQuantities);
    });
    document.getElementById("open-stock-list-modal").addEventListener("click", openStockListModal);
    document.getElementById("close-stock-list-modal").addEventListener("click", closeStockListModal);
    document.getElementById("cancel-stock-list-modal").addEventListener("click", closeStockListModal);
    document.getElementById("done-stock-list-pdf").addEventListener("click", closeStockListModal);
    document.getElementById("stock-list-select-all").addEventListener("click", () => setStockListWarehouseSelection(true));
    document.getElementById("stock-list-clear-all").addEventListener("click", () => setStockListWarehouseSelection(false));
    document.getElementById("stock-list-warehouses").addEventListener("change", updateStockListGenerateButton);
    document.getElementById("generate-stock-list-pdf").addEventListener("click", generateStockListPdf);
    document.getElementById("generate-another-stock-list").addEventListener("click", returnToStockListSelection);
    document.getElementById("download-stock-list-pdf").addEventListener("click", () => runStockListPdfAction("download"));
    document.getElementById("share-stock-list-pdf").addEventListener("click", () => runStockListPdfAction("share"));
    document.getElementById("print-stock-list-pdf").addEventListener("click", () => runStockListPdfAction("print"));
    document.querySelectorAll("input[name='stock-list-layout']").forEach(input => {
        input.addEventListener("change", updateStockListLayoutSelection);
    });
    document.getElementById("stockListModal").addEventListener("click", event => {
        if (event.target.id === "stockListModal") closeStockListModal();
    });
    document.getElementById("stockListModal").addEventListener("keydown", handleStockListModalKeydown);
    window.addEventListener("resize", handleQuantityTableResize);
    loadWarehouseQuantities();
});

const hiddenWarehouseStorageKey = "qty-hidden-warehouse-columns";
let hiddenWarehouseIds = readHiddenWarehouseIds();
let currentWarehouseQtyData = null;
let currentPeriodKey = null;
let quantityTableResizeTimer = null;
const warehouseDetailCache = new Map();
let stockListPdfBlob = null;
let stockListPdfFilename = null;
let stockListGenerating = false;
let stockListGenerationToken = 0;
let stockListWarehouseRequestToken = 0;
let stockListActionInProgress = false;
let stockListActionToken = 0;
let stockListReturnFocus = null;
const stockListObjectUrls = new Set();

function readHiddenWarehouseIds() {
    try {
        const stored = JSON.parse(localStorage.getItem(hiddenWarehouseStorageKey) || "[]");
        return new Set(Array.isArray(stored) ? stored.map(String) : []);
    } catch {
        return new Set();
    }
}

function setDefaultPeriod() {
    const today = new Date();
    const start = new Date(today);
    start.setDate(today.getDate() - ((today.getDay() + 6) % 7));
    const end = new Date(start);
    end.setDate(start.getDate() + 13);
    document.getElementById("qty-from").value = toLocalDateInput(start);
    document.getElementById("qty-to").value = toLocalDateInput(end);
}

function toLocalDateInput(date) {
    const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return localDate.toISOString().slice(0, 10);
}

async function loadWarehouseQuantities() {
    const body = document.getElementById("qty-table-body");
    body.innerHTML = '<tr><td class="qty-message">Loading warehouse quantities...</td></tr>';
    const startDate = document.getElementById("qty-from").value;
    const endDate = document.getElementById("qty-to").value;
    const periodKey = `${startDate}|${endDate}`;
    if (currentPeriodKey !== periodKey) {
        warehouseDetailCache.clear();
        currentPeriodKey = periodKey;
    }
    const params = new URLSearchParams({
        from: startDate,
        to: endDate,
    });
    try {
        const response = await request(`/inventory/qty/data?${params}`);
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.message || "Unable to load warehouse quantities.");
        }
        currentWarehouseQtyData = data;
        renderCurrentWarehouseQuantities();
    } catch (error) {
        body.innerHTML = "";
        const row = document.createElement("tr");
        const message = document.createElement("td");
        message.className = "qty-message";
        message.colSpan = Math.max(1, document.getElementById("qty-table-head").cells.length);
        message.textContent = error.message || "Unable to load warehouse quantities.";
        row.appendChild(message);
        body.appendChild(row);
    }
}

function renderCurrentWarehouseQuantities() {
    if (currentWarehouseQtyData) renderWarehouseQuantities(currentWarehouseQtyData);
}

function handleQuantityTableResize() {
    window.clearTimeout(quantityTableResizeTimer);
    quantityTableResizeTimer = window.setTimeout(() => {
        const header = document.querySelector("#qty-table-head .qty-description");
        if (header && currentWarehouseQtyData) {
            sizeDescriptionColumn(header, currentWarehouseQtyData.items);
        }
    }, 120);
}

function sizeDescriptionColumn(header, items) {
    const textMeasure = document.createElement("span");
    textMeasure.className = "qty-product-name";
    Object.assign(textMeasure.style, {
        position: "fixed",
        left: "-10000px",
        top: "0",
        display: "inline-block",
        visibility: "hidden",
        width: "max-content",
        maxWidth: "none",
        whiteSpace: "nowrap",
        overflowWrap: "normal",
    });
    document.body.appendChild(textMeasure);

    let longestDescriptionWidth = 0;
    let longestDescription = "Description";
    for (const item of items) {
        const description = item.description || "Unknown product";
        textMeasure.textContent = description;
        const descriptionWidth = textMeasure.getBoundingClientRect().width;
        if (descriptionWidth > longestDescriptionWidth) {
            longestDescriptionWidth = descriptionWidth;
            longestDescription = description;
        }
    }
    if (!items.length) {
        textMeasure.textContent = "Description";
        longestDescriptionWidth = textMeasure.getBoundingClientRect().width;
    }
    textMeasure.remove();
    longestDescriptionWidth = Math.ceil(longestDescriptionWidth);
    document.documentElement.style.setProperty("--qty-description-text-width", `${longestDescriptionWidth}px`);

    const contentMeasure = document.createElement("div");
    contentMeasure.className = "qty-description-content";
    Object.assign(contentMeasure.style, {
        position: "fixed",
        left: "-10000px",
        top: "0",
        visibility: "hidden",
        width: "max-content",
    });
    const expander = document.createElement("button");
    expander.className = "qty-expand";
    expander.type = "button";
    expander.textContent = "▶";
    const productText = document.createElement("span");
    productText.className = "qty-product-text";
    productText.style.width = `${longestDescriptionWidth}px`;
    productText.style.flex = "0 0 auto";
    const productName = document.createElement("span");
    productName.className = "qty-product-name";
    productName.textContent = longestDescription;
    productText.appendChild(productName);
    const viewLink = document.createElement("a");
    viewLink.className = "qty-product-view";
    contentMeasure.append(expander, productText, viewLink);
    document.body.appendChild(contentMeasure);
    const contentWidth = contentMeasure.getBoundingClientRect().width;
    contentMeasure.remove();

    const cellStyle = getComputedStyle(header);
    const horizontalPadding = parseFloat(cellStyle.paddingLeft) + parseFloat(cellStyle.paddingRight);
    const columnWidth = Math.ceil(contentWidth + horizontalPadding);
    document.documentElement.style.setProperty("--qty-description-column-width", `${columnWidth}px`);
}

function renderWarehouseQuantities(data) {
    const header = document.getElementById("qty-table-head");
    const body = document.getElementById("qty-table-body");
    header.replaceChildren();
    body.replaceChildren();
    renderWarehouseColumnControls(data.warehouses);

    const visibleWarehouses = data.warehouses.filter(warehouse => !hiddenWarehouseIds.has(String(warehouse.WhseLink)));
    const visibleWarehouseIds = new Set(visibleWarehouses.map(warehouse => String(warehouse.WhseLink)));

    const descriptionHeader = document.createElement("th");
    descriptionHeader.className = "qty-description";
    descriptionHeader.textContent = "Description";
    header.appendChild(descriptionHeader);
    sizeDescriptionColumn(descriptionHeader, data.items);
    for (const warehouse of visibleWarehouses) {
        const cell = document.createElement("th");
        const label = document.createElement("span");
        label.className = "qty-warehouse-heading";
        const name = document.createElement("span");
        name.textContent = warehouse.WhseDescription;
        const code = document.createElement("small");
        code.textContent = warehouse.WhseCode;
        label.append(name, code);
        cell.appendChild(label);
        header.appendChild(cell);
    }

    if (!data.warehouses.length) {
        appendMessageRow(body, "No warehouses are connected to your account.", 1);
        return;
    }
    if (!visibleWarehouses.length) {
        appendMessageRow(body, "All warehouse columns are hidden. Use the warehouse buttons above to show columns.", 1);
        return;
    }
    const searchTerm = document.getElementById("qty-search").value.trim().toLocaleLowerCase();
    const selectedStatuses = new Set(
        Array.from(document.querySelectorAll(".qty-status-option input:checked"), input => input.value)
    );
    const availabilityFilter = document.getElementById("qty-availability-filter").value;
    const filteredItems = data.items.filter(item => {
        const searchableText = `${item.description || ""} ${item.active_ingredient || ""}`.toLocaleLowerCase();
        const shownWarehouses = item.warehouses.filter(warehouse => visibleWarehouseIds.has(String(warehouse.id)));
        return searchableText.includes(searchTerm) && shownWarehouses.some(warehouse =>
            selectedStatuses.has(warehouse.status) && matchesAvailability(warehouse, availabilityFilter)
        );
    });

    if (!filteredItems.length) {
        appendMessageRow(body, "No products match this period, search, and status selection.", header.cells.length);
        return;
    }

    for (const item of filteredItems) {
        const summaryRow = document.createElement("tr");
        summaryRow.className = "qty-summary-row";
        const descriptionCell = document.createElement("td");
        descriptionCell.className = "qty-description";
        const descriptionContent = document.createElement("div");
        descriptionContent.className = "qty-description-content";
        const expander = document.createElement("button");
        expander.type = "button";
        expander.className = "qty-expand";
        expander.setAttribute("aria-expanded", "false");
        expander.setAttribute("aria-label", `Show warehouse details for ${item.description}`);
        expander.innerHTML = '<span aria-hidden="true">▶</span>';
        const productText = document.createElement("span");
        productText.className = "qty-product-text";
        const productName = document.createElement("span");
        productName.className = "qty-product-name";
        productName.textContent = item.description || "Unknown product";
        productText.appendChild(productName);
        if (item.active_ingredient) {
            const ingredient = document.createElement("small");
            ingredient.className = "qty-active-ingredient";
            ingredient.textContent = item.active_ingredient;
            productText.appendChild(ingredient);
        }
        const viewLink = document.createElement("a");
        viewLink.className = "qty-product-view";
        viewLink.href = `/inventory/product/${encodeURIComponent(item.stock_id)}`;
        viewLink.title = "View product details";
        viewLink.setAttribute("aria-label", `View product details for ${item.description || "product"}`);
        viewLink.innerHTML = '<i class="fas fa-eye" aria-hidden="true"></i>';
        descriptionContent.append(expander, productText, viewLink);
        descriptionCell.appendChild(descriptionContent);
        summaryRow.appendChild(descriptionCell);

        const detailRow = document.createElement("tr");
        detailRow.className = "qty-detail-row";
        detailRow.hidden = true;
        const detailCell = document.createElement("td");
        detailCell.colSpan = visibleWarehouses.length + 1;
        detailCell.textContent = "Expand this product to load warehouse details.";
        detailRow.appendChild(detailCell);

        const warehousesById = new Map(item.warehouses.map(warehouse => [String(warehouse.id), warehouse]));
        for (const warehouse of visibleWarehouses) {
            const quantity = warehousesById.get(String(warehouse.WhseLink));
            const cell = document.createElement("td");
            cell.className = "qty-available-cell";
            if (!quantity || !quantity.is_linked) {
                cell.textContent = "—";
                cell.classList.add("qty-unlinked");
                cell.title = "Not linked to this warehouse";
                summaryRow.appendChild(cell);
                continue;
            }
            const quantityChip = document.createElement("span");
            quantityChip.className = `qty-quantity ${quantity.status}`;
            quantityChip.textContent = formatQuantity(quantity.qty_available);
            cell.title = statusLabel(quantity.status);
            cell.setAttribute("aria-label", `${warehouse.WhseDescription}: ${quantityChip.textContent} available; ${statusLabel(quantity.status)}`);
            cell.appendChild(quantityChip);
            summaryRow.appendChild(cell);
        }

        let detailLoading = false;
        expander.addEventListener("click", async () => {
            const expanded = expander.getAttribute("aria-expanded") === "true";
            expander.setAttribute("aria-expanded", String(!expanded));
            expander.setAttribute("aria-label", `${expanded ? "Show" : "Hide"} warehouse details for ${item.description}`);
            detailRow.hidden = expanded;
            if (expanded || detailLoading) return;

            const renderVisibleDetails = warehouses => {
                const visibleDetails = warehouses
                    .filter(warehouse => visibleWarehouseIds.has(String(warehouse.id)))
                    .filter(warehouse => matchesAvailability(warehouse, availabilityFilter));
                detailCell.replaceChildren(renderWarehouseDetails(item.stock_id, visibleDetails));
            };
            if (warehouseDetailCache.has(item.stock_id)) {
                renderVisibleDetails(warehouseDetailCache.get(item.stock_id));
                return;
            }

            detailLoading = true;
            detailCell.textContent = "Loading warehouse details...";
            try {
                const params = new URLSearchParams({
                    from: document.getElementById("qty-from").value,
                    to: document.getElementById("qty-to").value,
                });
                const response = await request(`/inventory/qty/detail/${item.stock_id}?${params}`);
                const result = await response.json();
                if (!response.ok || !result || !result.success) {
                    throw new Error(result.message || "Unable to load warehouse details.");
                }
                warehouseDetailCache.set(item.stock_id, result.warehouses || []);
                renderVisibleDetails(warehouseDetailCache.get(item.stock_id));
            } catch (error) {
                detailCell.textContent = error.message || "Unable to load warehouse details. Collapse and reopen to retry.";
            } finally {
                detailLoading = false;
            }
        });
        body.append(summaryRow, detailRow);
    }
}

function renderWarehouseColumnControls(warehouses) {
    const controls = document.getElementById("qty-column-controls");
    controls.replaceChildren();
    const label = document.createElement("span");
    label.className = "qty-column-label";
    label.textContent = "Warehouses";
    controls.appendChild(label);

    const warehouseIds = new Set(warehouses.map(warehouse => String(warehouse.WhseLink)));
    hiddenWarehouseIds = new Set([...hiddenWarehouseIds].filter(id => warehouseIds.has(id)));
    for (const warehouse of warehouses) {
        const id = String(warehouse.WhseLink);
        const button = document.createElement("button");
        button.type = "button";
        button.className = "qty-column-toggle";
        button.textContent = warehouse.WhseCode;
        button.title = `${hiddenWarehouseIds.has(id) ? "Show" : "Hide"} ${warehouse.WhseDescription}`;
        button.setAttribute("aria-pressed", String(!hiddenWarehouseIds.has(id)));
        button.addEventListener("click", () => {
            if (hiddenWarehouseIds.has(id)) hiddenWarehouseIds.delete(id);
            else hiddenWarehouseIds.add(id);
            saveHiddenWarehouseIds();
            renderCurrentWarehouseQuantities();
        });
        controls.appendChild(button);
    }

    const reset = document.createElement("button");
    reset.type = "button";
    reset.className = "qty-columns-reset";
    reset.textContent = "Show all";
    reset.addEventListener("click", () => {
        hiddenWarehouseIds.clear();
        saveHiddenWarehouseIds();
        renderCurrentWarehouseQuantities();
    });
    controls.appendChild(reset);
}

function saveHiddenWarehouseIds() {
    try {
        localStorage.setItem(hiddenWarehouseStorageKey, JSON.stringify([...hiddenWarehouseIds]));
    } catch {
        // The page remains usable when local storage is unavailable.
    }
}

function matchesAvailability(warehouse, filter) {
    if (filter === "in-stock") return warehouse.is_linked && warehouse.qty_available > 0;
    if (filter === "out-of-stock") return !warehouse.is_linked || warehouse.qty_available <= 0;
    return true;
}

function isoWeekStringForDate(dateValue) {
    const date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) return "";
    const utcDate = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
    const dayNum = utcDate.getUTCDay() || 7;
    utcDate.setUTCDate(utcDate.getUTCDate() + 4 - dayNum);
    const yearStart = new Date(Date.UTC(utcDate.getUTCFullYear(), 0, 1));
    const weekNo = Math.ceil((((utcDate - yearStart) / 86400000) + 1) / 7);
    return `${utcDate.getUTCFullYear()}-${String(weekNo).padStart(2, "0")}`;
}

function buildWarehouseDetailQueryString() {
    const fromValue = document.getElementById("qty-from")?.value;
    const toValue = document.getElementById("qty-to")?.value;
    if (!fromValue || !toValue) return "";
    const params = new URLSearchParams();
    const fromWeek = isoWeekStringForDate(fromValue);
    const toWeek = isoWeekStringForDate(toValue);
    if (fromWeek) params.set("from_week", fromWeek);
    if (toWeek) params.set("to_week", toWeek);
    return params.toString() ? `?${params.toString()}` : "";
}

function renderWarehouseSprayDetails(stockId, warehouse, container) {
    const detailTable = document.createElement("table");
    detailTable.className = "qty-detail-spray-table";
    detailTable.innerHTML = `
        <thead>
            <tr>
                <th>Spray No</th>
                <th>Description</th>
                <th class="numeric">Recommended</th>
                <th class="numeric">Finalised</th>
                <th>Unit</th>
            </tr>
        </thead>
        <tbody>
            <tr><td colspan="5">Loading spray details...</td></tr>
        </tbody>
    `;
    container.replaceChildren(detailTable);

    const query = buildWarehouseDetailQueryString();
    request(`/agri/suggested-order/detail/${encodeURIComponent(stockId)}/warehouse/${encodeURIComponent(warehouse.id)}${query}`)
        .then(async response => {
            const payload = await response.json();
            if (!response.ok || !payload.success) {
                throw new Error(payload.message || "Unable to load spray details.");
            }
            const body = detailTable.querySelector("tbody");
            if (!payload.sprays || !payload.sprays.length) {
                body.innerHTML = '<tr><td colspan="5">No spray details for this warehouse in the selected period.</td></tr>';
                return;
            }
            body.innerHTML = payload.sprays.map(spray => `
                <tr title="Open spray ${spray.spray_h_no}" style="cursor:pointer;" onclick="window.location.href='/agri/spray/${encodeURIComponent(spray.spray_id)}'">
                    <td>${spray.spray_h_no || "—"}</td>
                    <td>${spray.spray_h_description || "—"}</td>
                    <td class="numeric">${formatQuantity(spray.recommended_qty)}</td>
                    <td class="numeric">${formatQuantity(spray.finalised_qty)}</td>
                    <td>${spray.stocking_uom || "—"}</td>
                </tr>
            `).join("");
        })
        .catch(error => {
            detailTable.querySelector("tbody").innerHTML = `<tr><td colspan="5">${error.message || "Unable to load spray details."}</td></tr>`;
        });
}

function renderWarehouseDetails(stockId, warehouses) {
    const wrapper = document.createElement("div");
    wrapper.className = "qty-detail-wrap";
    const table = document.createElement("table");
    table.className = "qty-detail-table";
    const head = document.createElement("thead");
    const headRow = document.createElement("tr");
    const columnLabels = ["Warehouse", "Needed", "On hand", "PO", "IBT", "Status"];
    columnLabels.forEach((label, index) => {
        const cell = document.createElement("th");
        cell.textContent = label;
        if (index >= 1 && index <= 4) cell.className = "numeric";
        headRow.appendChild(cell);
    });
    head.appendChild(headRow);
    table.appendChild(head);

    const body = document.createElement("tbody");
    for (const warehouse of warehouses) {
        const row = document.createElement("tr");
        const nameCell = document.createElement("td");
        nameCell.className = "qty-detail-warehouse-cell";
        const label = document.createElement("span");
        label.textContent = `${warehouse.code} - ${warehouse.name}`;
        nameCell.appendChild(label);

        const detailRow = document.createElement("tr");
        detailRow.className = "qty-detail-spray-row";
        detailRow.hidden = true;
        const detailCell = document.createElement("td");
        detailCell.colSpan = 6;
        detailCell.textContent = "Loading spray details...";
        detailRow.appendChild(detailCell);

        if (warehouse.is_linked) {
            const expand = document.createElement("button");
            expand.type = "button";
            expand.className = "qty-detail-expand";
            expand.setAttribute("aria-expanded", "false");
            expand.textContent = "+";
            expand.title = `Show spray details for ${warehouse.name}`;
            expand.addEventListener("click", () => {
                const shouldExpand = expand.getAttribute("aria-expanded") === "false";
                expand.setAttribute("aria-expanded", String(shouldExpand));
                expand.textContent = shouldExpand ? "−" : "+";
                detailRow.hidden = !shouldExpand;
                if (shouldExpand) {
                    detailCell.textContent = "";
                    renderWarehouseSprayDetails(stockId, warehouse, detailCell);
                }
            });
            nameCell.insertBefore(expand, label);
        } else {
            const statusCell = document.createElement("td");
            statusCell.textContent = "Not linked";
            statusCell.className = "qty-unlinked";
            row.appendChild(nameCell);
            for (let index = 0; index < 4; index += 1) {
                const cell = document.createElement("td");
                cell.className = "numeric qty-unlinked";
                cell.textContent = "—";
                row.appendChild(cell);
            }
            row.appendChild(statusCell);
            body.appendChild(row);
            continue;
        }

        row.appendChild(nameCell);
        for (const quantity of [warehouse.qty_needed, warehouse.qty_available, warehouse.qty_on_po, warehouse.qty_on_ibt]) {
            const cell = document.createElement("td");
            cell.className = "numeric";
            cell.textContent = formatQuantity(quantity);
            row.appendChild(cell);
        }
        const statusCell = document.createElement("td");
        const status = document.createElement("span");
        status.className = `qty-status ${warehouse.status}`;
        status.textContent = statusLabel(warehouse.status);
        statusCell.appendChild(status);
        row.appendChild(statusCell);
        body.appendChild(row);
        body.appendChild(detailRow);
    }
    table.appendChild(body);
    wrapper.appendChild(table);
    return wrapper;
}

function appendTextCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = value || "—";
    row.appendChild(cell);
}

function appendMessageRow(body, text, colSpan) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.className = "qty-message";
    cell.colSpan = colSpan;
    cell.textContent = text;
    row.appendChild(cell);
    body.appendChild(row);
}

function statusLabel(status) {
    return ({ enough: "Enough stock", incoming: "Incoming covers need", action: "Action required" })[status] || "Action required";
}

function formatQuantity(value) {
    return Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 2 });
}

async function openStockListModal() {
    const modal = document.getElementById("stockListModal");
    const list = document.getElementById("stock-list-warehouses");
    const requestToken = ++stockListWarehouseRequestToken;
    stockListReturnFocus = document.activeElement;
    clearStockListPdf();
    showStockListSelectionView();
    modal.classList.remove("hidden");
    modal.setAttribute("aria-hidden", "false");
    list.replaceChildren();
    list.textContent = "Loading warehouses...";
    document.getElementById("stock-list-error").hidden = true;
    document.getElementById("stock-list-ready-feedback").textContent = "";
    updateStockListGenerateButton();
    document.getElementById("close-stock-list-modal").focus();

    try {
        const response = await request("/inventory/qty/warehouses");
        const result = await response.json().catch(() => null);
        if (requestToken !== stockListWarehouseRequestToken || modal.classList.contains("hidden")) return;
        if (!response.ok || !result || !result.success || !Array.isArray(result.warehouses)) {
            throw new Error((result && result.message) || "Unable to load warehouses.");
        }

        list.replaceChildren();
        const visibleIds = currentWarehouseQtyData
            ? currentWarehouseQtyData.warehouses
                .filter(warehouse => !hiddenWarehouseIds.has(String(warehouse.WhseLink)))
                .map(warehouse => String(warehouse.WhseLink))
            : [];
        const selectedIds = new Set(visibleIds.length
            ? visibleIds
            : result.warehouses.map(warehouse => String(warehouse.WhseLink)));

        for (const warehouse of result.warehouses) {
            const label = document.createElement("label");
            label.className = "stock-list-warehouse-option";
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.value = String(warehouse.WhseLink);
            checkbox.checked = selectedIds.has(checkbox.value);
            const name = document.createElement("span");
            name.textContent = `${warehouse.WhseCode} - ${warehouse.WhseDescription}`;
            label.append(checkbox, name);
            list.appendChild(label);
        }
        if (!result.warehouses.length) {
            list.textContent = "No warehouses are available to your account.";
        }
        updateStockListGenerateButton();
    } catch (requestError) {
        if (requestToken !== stockListWarehouseRequestToken || modal.classList.contains("hidden")) return;
        list.replaceChildren();
        showStockListError(requestError.message || "Unable to load warehouses.");
    }
}

function closeStockListModal() {
    const modal = document.getElementById("stockListModal");
    stockListWarehouseRequestToken += 1;
    stockListGenerationToken += 1;
    stockListGenerating = false;
    clearStockListPdf();
    showStockListSelectionView();
    modal.classList.add("hidden");
    modal.setAttribute("aria-hidden", "true");
    document.getElementById("generate-stock-list-pdf").textContent = "Generate PDF";
    document.getElementById("generate-stock-list-pdf").removeAttribute("aria-busy");
    updateStockListGenerateButton();
    const returnFocus = stockListReturnFocus;
    stockListReturnFocus = null;
    if (returnFocus && returnFocus.isConnected) returnFocus.focus();
}

function handleStockListModalKeydown(event) {
    if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        closeStockListModal();
        return;
    }
    if (event.key !== "Tab") return;

    const dialog = document.querySelector("#stockListModal [role='dialog']");
    const focusable = Array.from(dialog.querySelectorAll(
        "button:not(:disabled), input:not(:disabled), [tabindex]:not([tabindex='-1'])"
    )).filter(element => !element.closest("[hidden]"));
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
    }
}

function showStockListSelectionView() {
    document.getElementById("stockListSelectionView").hidden = false;
    document.getElementById("stockListReadyView").hidden = true;
}

function setStockListWarehouseSelection(selected) {
    document.querySelectorAll("#stock-list-warehouses input[type='checkbox']").forEach(checkbox => {
        checkbox.checked = selected;
    });
    updateStockListGenerateButton();
}

function updateStockListGenerateButton() {
    const checkboxes = Array.from(document.querySelectorAll("#stock-list-warehouses input[type='checkbox']"));
    const selectedCount = checkboxes.filter(checkbox => checkbox.checked).length;
    document.getElementById("stock-list-selected-count").textContent =
        `${selectedCount} warehouse${selectedCount === 1 ? "" : "s"} selected`;
    checkboxes.forEach(checkbox => {
        checkbox.closest(".stock-list-warehouse-option").classList.toggle("is-selected", checkbox.checked);
    });
    document.getElementById("generate-stock-list-pdf").disabled = selectedCount === 0 || stockListGenerating;
}

function updateStockListLayoutSelection() {
    document.querySelectorAll(".stock-list-layout-option").forEach(option => {
        const radio = option.querySelector("input[type='radio']");
        option.classList.toggle("is-selected", radio.checked);
    });
}

function showStockListError(message) {
    const error = document.getElementById("stock-list-error");
    error.textContent = message;
    error.hidden = false;
}

function setStockListReadyFeedback(message) {
    document.getElementById("stock-list-ready-feedback").textContent = message;
}

function clearStockListPdf() {
    stockListPdfBlob = null;
    stockListPdfFilename = null;
    stockListActionToken += 1;
    stockListActionInProgress = false;
    document.querySelectorAll(".stock-list-ready-actions button").forEach(button => {
        button.disabled = false;
    });
}

function returnToStockListSelection() {
    clearStockListPdf();
    setStockListReadyFeedback("");
    showStockListSelectionView();
    updateStockListGenerateButton();
    document.getElementById("generate-stock-list-pdf").focus();
}

async function generateStockListPdf() {
    if (stockListGenerating) return;
    const button = document.getElementById("generate-stock-list-pdf");
    const selectedIds = Array.from(
        document.querySelectorAll("#stock-list-warehouses input[type='checkbox']:checked"),
        checkbox => Number(checkbox.value)
    );
    if (!selectedIds.length) {
        showStockListError("Select at least one warehouse.");
        return;
    }
    const layoutInput = document.querySelector("input[name='stock-list-layout']:checked");
    if (!layoutInput) {
        showStockListError("Choose a PDF layout.");
        return;
    }

    stockListGenerating = true;
    const generationToken = ++stockListGenerationToken;
    button.textContent = "Generating...";
    button.setAttribute("aria-busy", "true");
    document.getElementById("stock-list-error").hidden = true;
    updateStockListGenerateButton();
    try {
        const response = await request("/inventory/qty/stock-list.pdf", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({warehouse_ids: selectedIds, layout: layoutInput.value}),
        });
        const contentType = response.headers.get("Content-Type") || "";
        if (!response.ok || !contentType.includes("application/pdf")) {
            let message = "Could not generate the stock list PDF.";
            if (contentType.includes("application/json")) {
                const result = await response.json().catch(() => null);
                message = (result && result.message) || message;
            } else if (response.redirected) {
                message = "Your session may have expired. Sign in again and retry.";
            }
            throw new Error(message);
        }

        const blob = await response.blob();
        if (generationToken !== stockListGenerationToken) return;
        const contentDisposition = response.headers.get("Content-Disposition") || "";
        const filenameMatch = contentDisposition.match(/filename="?([^";]+)"?/i);
        stockListPdfBlob = blob;
        stockListPdfFilename = filenameMatch ? filenameMatch[1] : "Warehouse_Stock_List.pdf";
        document.getElementById("stockListSelectionView").hidden = true;
        document.getElementById("stockListReadyView").hidden = false;
        setStockListReadyFeedback("");
        document.getElementById("download-stock-list-pdf").focus();
    } catch (error) {
        if (generationToken === stockListGenerationToken) {
            showStockListError(error.message || "Could not generate the stock list PDF.");
        }
    } finally {
        if (generationToken === stockListGenerationToken) {
            stockListGenerating = false;
            button.textContent = "Generate PDF";
            button.removeAttribute("aria-busy");
            updateStockListGenerateButton();
        }
    }
}

async function runStockListPdfAction(action) {
    if (stockListActionInProgress || !stockListPdfBlob || !stockListPdfFilename) return;
    stockListActionInProgress = true;
    const actionToken = ++stockListActionToken;
    const actionButtons = Array.from(document.querySelectorAll(".stock-list-ready-actions button"));
    setStockListReadyFeedback("");
    actionButtons.forEach(button => { button.disabled = true; });
    try {
        let feedback = "";
        if (action === "download") {
            downloadStockListPdf(stockListPdfBlob, stockListPdfFilename);
            feedback = "The PDF download has started.";
        } else if (action === "share") {
            feedback = await shareStockListPdf(stockListPdfBlob, stockListPdfFilename);
        } else if (action === "print") {
            feedback = printStockListPdf(stockListPdfBlob, stockListPdfFilename);
        }
        if (feedback && actionToken === stockListActionToken) setStockListReadyFeedback(feedback);
    } catch (error) {
        if (actionToken === stockListActionToken) {
            setStockListReadyFeedback(error.message || "The PDF action could not be completed.");
        }
    } finally {
        if (actionToken === stockListActionToken) {
            stockListActionInProgress = false;
            actionButtons.forEach(button => { button.disabled = false; });
        }
    }
}

async function shareStockListPdf(blob, filename) {
    if (typeof File === "undefined" || !navigator.share || !navigator.canShare) {
        return "File sharing is not available in this browser. Download the PDF to share it through your preferred app.";
    }
    const file = new File([blob], filename, {type: "application/pdf"});
    let canShareFile = false;
    try {
        canShareFile = navigator.canShare({files: [file]});
    } catch (_) {
        canShareFile = false;
    }
    if (!canShareFile) {
        return "File sharing is not available in this browser. Download the PDF to share it through your preferred app.";
    }
    try {
        await navigator.share({files: [file], title: "Warehouse Stock List"});
        return "The PDF was shared.";
    } catch (error) {
        if (error && error.name === "AbortError") return "";
        throw error;
    }
}

function printStockListPdf(blob, filename) {
    const printWindow = window.open("about:blank", "_blank");
    if (!printWindow) {
        downloadStockListPdf(blob, filename);
        return "Your browser blocked the print window, so the PDF was downloaded instead.";
    }

    const objectUrl = createStockListObjectUrl(blob);
    let cleanupTimer;
    let cleanedUp = false;
    const cleanup = () => {
        if (cleanedUp) return;
        cleanedUp = true;
        window.clearInterval(cleanupTimer);
        printWindow.removeEventListener("load", onLoad);
        printWindow.removeEventListener("afterprint", cleanup);
        revokeStockListObjectUrl(objectUrl);
    };
    const fallbackToDownload = () => {
        cleanup();
        if (!printWindow.closed) printWindow.close();
        downloadStockListPdf(blob, filename);
        setStockListReadyFeedback("This browser could not open the print view. The PDF was downloaded instead.");
    };
    const onLoad = () => {
        try {
            if (typeof printWindow.print !== "function") {
                fallbackToDownload();
                return;
            }
            printWindow.focus();
            printWindow.addEventListener("afterprint", cleanup, {once: true});
            printWindow.print();
        } catch (_) {
            fallbackToDownload();
        }
    };

    printWindow.addEventListener("load", onLoad, {once: true});
    cleanupTimer = window.setInterval(() => {
        if (printWindow.closed) cleanup();
    }, 1000);
    try {
        printWindow.location.replace(objectUrl);
    } catch (_) {
        fallbackToDownload();
        return "The print view could not be opened. The PDF was downloaded instead.";
    }
    return "The PDF opened in a new tab. Use the browser print controls to print it.";
}

function downloadStockListPdf(blob, filename) {
    const objectUrl = createStockListObjectUrl(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => revokeStockListObjectUrl(objectUrl), 1000);
}

function createStockListObjectUrl(blob) {
    const objectUrl = URL.createObjectURL(blob);
    stockListObjectUrls.add(objectUrl);
    return objectUrl;
}

function revokeStockListObjectUrl(objectUrl) {
    if (!stockListObjectUrls.delete(objectUrl)) return;
    URL.revokeObjectURL(objectUrl);
}