const activeImports = new Map();

function showImportToast(service, mode) {
    let region = document.getElementById("import-toast-region");
    if (!region) {
        region = document.createElement("div");
        region.id = "import-toast-region";
        region.className = "import-toast-region";
        region.setAttribute("aria-live", "polite");
        region.setAttribute("aria-relevant", "additions text");
        document.body.appendChild(region);
    }

    const toast = document.createElement("section");
    toast.className = "import-toast";
    toast.setAttribute("role", "status");

    const heading = document.createElement("strong");
    heading.className = "import-toast-heading";
    heading.textContent = `${service} ${mode} import`;

    const status = document.createElement("span");
    status.className = "import-toast-status";
    status.textContent = "Starting...";

    const spinner = document.createElement("span");
    spinner.className = "import-toast-spinner";
    spinner.setAttribute("aria-hidden", "true");

    toast.append(heading, status, spinner);
    region.appendChild(toast);

    let removalTimer;
    return {
        update(message) {
            status.textContent = message;
        },
        finish(result, message) {
            clearTimeout(removalTimer);
            toast.classList.remove("import-toast-success", "import-toast-error");
            toast.classList.add(result === "success" ? "import-toast-success" : "import-toast-error");
            status.textContent = message;
            spinner.remove();
            removalTimer = setTimeout(() => toast.remove(), 8000);
        }
    };
}

function beginImport(service, mode) {
    if (activeImports.has(service)) {
        const toast = showImportToast(service, mode);
        toast.finish("error", `A ${service} import is already running.`);
        return null;
    }

    const operation = { toast: showImportToast(service, mode), eventSource: null };
    activeImports.set(service, operation);
    return operation;
}

function finishImport(service, operation, result, message) {
    if (activeImports.get(service) !== operation) return;
    if (operation.eventSource) operation.eventSource.close();
    operation.toast.finish(result, message);
    activeImports.delete(service);
}

document.getElementById("manualImportForm").addEventListener("submit", async function (event) {
    event.preventDefault();
    const button = document.getElementById("manualImportBtn");
    const service = document.getElementById("manualService").value;
    const operation = beginImport(service, "Manual");
    if (!operation) return;
    operation.toast.update("Uploading and processing file...");

    button.disabled = true;
    button.textContent = "Processing...";

    try {
        const response = await fetch("/market/import/manual_import", {
            method: "POST",
            body: new FormData(this)
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
            throw new Error(data.message || "Manual import failed.");
        }
        finishImport(service, operation, "success", data.message || "Import completed.");
        this.reset();
        fetchImportedData();
    } catch (error) {
        finishImport(service, operation, "error", error.message || "Manual import failed.");
    } finally {
        if (activeImports.get(service) === operation) activeImports.delete(service);
        button.disabled = false;
        button.textContent = "Process File";
    }
});

document.getElementById("autoImportForm").addEventListener("submit", function (event) {
    event.preventDefault();

    const service = document.getElementById("service").value;
    let startDate, endDate;

    if (service === "Technofresh") {
        startDate = document.getElementById("start_date").value;
        endDate = document.getElementById("end_date").value;

        // Convert input dates to Date objects
        const start = new Date(startDate);
        const end = new Date(endDate);

        // Check if end date is before start date
        if (start > end) {
            Swal.fire({
                icon: "error",
                title: "Invalid Date Range",
                text: "Start date cannot be later than end date."
            });
            return;
        }

        // Check if the date range exceeds 7 days
        const differenceInDays = (end - start) / (1000 * 60 * 60 * 24);
        if (differenceInDays > 7) {
            Swal.fire({
                icon: "error",
                title: "Date Range Too Large",
                text: "Please select a date range of 7 days or less."
            });
            return;
        }

    } else if (service === "FreshLinq") {
        startDate = document.getElementById("sales_date").value;
        endDate = startDate; // Only one date needed for FreshLinq

        // Convert input date to Date object
        const selectedDate = new Date(startDate);
        const oneYearAgo = new Date();
        oneYearAgo.setFullYear(oneYearAgo.getFullYear() - 2); // Calculate one year ago

        // Ensure date is not older than a year
        if (selectedDate < oneYearAgo) {
            Swal.fire({
                icon: "error",
                title: "Invalid Date",
                text: "The selected date cannot be more than a year ago."
            });
            return;
        }
    } else {
        Swal.fire({
            icon: "error",
            title: "Invalid Service",
            text: "Please select a valid service."
        });
        return;
    }

    const operation = beginImport(service, "Automatic");
    if (!operation) return;
    operation.toast.update("Connecting...");

    const params = new URLSearchParams({ start_date: startDate, end_date: endDate, service });
    const source = new EventSource(`/market/import/auto_import?${params}`);
    operation.eventSource = source;

    source.onmessage = function (event) {
        if (activeImports.get(service) !== operation) return;
        const message = event.data.replace(/^data:\s*/, "");
        operation.toast.update(message);

        if (message.includes("SUCCESS")) {
            finishImport(service, operation, "success", message);
            fetchImportedData();
        } else if (message.includes("ERROR")) {
            finishImport(service, operation, "error", message);
        }
    };

    source.onerror = function () {
        if (activeImports.get(service) !== operation) return;
        finishImport(service, operation, "error", "Connection lost before the import completed.");
    };
});



document.addEventListener("DOMContentLoaded", () => {
    fetchImportedData();

    document.querySelectorAll(".filter-buttons button").forEach(button => {
        button.addEventListener("click", function () {
            document.querySelectorAll(".filter-buttons button").forEach(btn => btn.classList.remove("active"));
            this.classList.add("active");
            filterTable(this.id.replace("Btn", "").toLowerCase()); // Call filterTable with the correct type
        });
    });
});

document.addEventListener("DOMContentLoaded", function () {
    const serviceDropdown = document.getElementById("service");
    const technofreshFields = document.getElementById("technofreshFields");
    const freshlinqFields = document.getElementById("freshlinqFields");
    const unknownService = document.getElementById("unknownService");
    const autoImportBtn = document.getElementById("autoImportBtn");

    serviceDropdown.addEventListener("change", function () {
        // Reset visibility
        technofreshFields.classList.add("d-none");
        freshlinqFields.classList.add("d-none");
        unknownService.classList.add("d-none");
        autoImportBtn.classList.add("d-none");

        // Show the correct fields based on the selection
        const selectedService = serviceDropdown.value;

        if (selectedService === "Technofresh") {
            technofreshFields.classList.remove("d-none");
            autoImportBtn.classList.remove("d-none");
        } else if (selectedService === "FreshLinq") {
            freshlinqFields.classList.remove("d-none");
            autoImportBtn.classList.remove("d-none");
        } else {
            unknownService.classList.remove("d-none");
        }
    });
});
