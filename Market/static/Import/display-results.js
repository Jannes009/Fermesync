let currentSearchValue = "";
let currentFilterType = "all"; // or default to "all" if needed
const matchingConsignments = new Set();

function showMatchToast(options) {
    return Swal.mixin({
        toast: true,
        position: "top-end",
        showConfirmButton: false
    }).fire(options);
}

// Function to format amounts with South African Rand
function formatCurrency(amount) {
    if (amount === null || amount === undefined || amount === '') {
        return '-';
    }
    
    // Convert to number and check if it's valid
    const num = parseFloat(amount);
    if (isNaN(num)) {
        return '-';
    }
    
    // Format as South African Rand with 2 decimal places
    return new Intl.NumberFormat('en-ZA', {
        style: 'currency',
        currency: 'ZAR',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(num);
}

function fetchImportedData(filter = "matched") {
    let table = document.getElementById("resultsTable");
    let tbody = table.querySelector("tbody");

    tbody.innerHTML = `<tr><td colspan="10">Loading...</td></tr>`;

    return fetch("/market/import/get_imported_results")
        .then(response => response.json())
        .then(data => {
            importedData = data; // Store the data for filtering
            currentFilterType = filter;
            document.querySelectorAll(".filter-buttons button").forEach(button => {
                button.classList.remove("active");
            });
            const activeButtonId = {
                matched: "matchedBtn",
                linked: "linkedBtn",
                nomatch: "noMatchBtn"
            }[filter] || "matchedBtn";
            document.getElementById(activeButtonId).classList.add("active");
            filterTable(filter);
        })
        .catch(error => {
            console.error("Error fetching imported data:", error);
            tbody.innerHTML = `<tr><td colspan="10">Error loading data. Please try again.</td></tr>`;
        });
}

function displayTable(data) {
    let tbody = document.getElementById("resultsTable").querySelector("tbody");
    tbody.innerHTML = "";

    if (!data || data.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10">No records found.</td></tr>`;
        return;
    }

    data.forEach(row => {
        let tr = document.createElement("tr");

        // Make Delivery Note No clickable for matched and linked rows
        let isMatched = row.LINConsignmentIDExist === 0 && row.HEADelNoteNoExist === 1;
        let isLinked = row.LINConsignmentIDExist === 1;
        let delNoteNoCell = '-';
        if (row.DelNoteNo) {
            if (isMatched || isLinked) {
                delNoteNoCell = `<a href="/market/delivery-note/${row.DelNoteNo}" target="_blank" style="color:#2563eb;text-decoration:underline;">${row.DelNoteNo}</a>`;
            } else {
                delNoteNoCell = `<span class="supplier-ref-text">${row.DelNoteNo}</span>`;
            }
        }
;
        let detailsButton = ``
        let deleteButton = ``
        // Only show the edit button in No Match mode, show delete button in no match mode
        if (row.LINConsignmentIDExist !== 1 && row.HEADelNoteNoExist === 0) {
            delNoteNoCell += `
                <button class="btn btn-sm btn-warning edit-supplier-ref" 
                    data-consignment="${row.ConsignmentID}" 
                    data-supplier-ref="${row.DelNoteNo || ""}">
                    Edit
                </button>
            `;
            deleteButton += `
            <td>
                <button class="btn btn-sm discard-consignment-btn" data-consignment="${row.ConsignmentID}" title="Discard">
                    <img src="/market/static/Image/recycle-bin.png" alt="Discard" style="width:18px;height:18px;vertical-align:middle;" />
                </button>
            </td>
            `;
        }

        // Only show the confirm button in Matched mode, show delete button in matched mode
        if (row.LINConsignmentIDExist !== 1 && row.HEADelNoteNoExist === 1) {
            const isLinking = matchingConsignments.has(String(row.ConsignmentID));
            detailsButton += `
            <td>
                <button class="btn btn-sm btn-primary view-details-btn" data-consignment="${row.ConsignmentID}" ${isLinking ? "disabled" : ""}>${isLinking ? "Linking..." : "Confirm"}</button>
            </td>
            `;
            deleteButton += `
            <td>
                <button class="btn btn-sm discard-consignment-btn" data-consignment="${row.ConsignmentID}" title="Discard">
                    <img src="/market/static/Image/recycle-bin.png" alt="Discard" style="width:18px;height:18px;vertical-align:middle;" />
                </button>
            </td>
            `;
        }

        tr.innerHTML = `
            <td><button class="btn expand-btn" data-consignment="${row.ConsignmentID}">▶</button></td>
            <td>${row.Agent || '-'}</td>
            <td>${delNoteNoCell}</td>
            <td>${row.Product || '-'}</td>
            <td>${row.Class || '-'}</td>
            <td>${row.Size || '-'}</td>
            <td>${row.Variety || '-'}</td>
            <td>${row.Brand || '-'}</td>
            <td>${row.QtySent || '-'}</td>
            <td>${formatCurrency(row.AveragePrice || 0)}</td>
            ${detailsButton}
            ${deleteButton}
        `;
        tbody.appendChild(tr);

        // Add event listeners for buttons within this row
        let editButton = tr.querySelector(".edit-supplier-ref");
        if (editButton) {
            editButton.addEventListener("click", function () {
                let consignmentId = this.getAttribute("data-consignment");
                let currentValue = this.getAttribute("data-supplier-ref");
                showEditSupplierRefModal(consignmentId, currentValue);
            });
        }

        let discardButton = tr.querySelector(".discard-consignment-btn");
        if (discardButton) {
            discardButton.addEventListener("click", function () {
                let consignmentId = this.getAttribute("data-consignment");
                Swal.fire({
                    title: "Are you sure?",
                    text: "This will discard the consignment (mark as deleted).",
                    icon: "warning",
                    showCancelButton: true,
                    confirmButtonText: "Yes, discard it!",
                    cancelButtonText: "Cancel"
                }).then(result => {
                    if (result.isConfirmed) {
                        discardConsignment(consignmentId);
                    }
                });
            });
        }

        let viewDetailsButton = tr.querySelector(".view-details-btn");
        if (viewDetailsButton) {
            viewDetailsButton.addEventListener("click", function () {
                let consignmentId = this.getAttribute("data-consignment");
                showConsignmentDetails(consignmentId);
            });
        }

        let expandButton = tr.querySelector(".expand-btn");
        if (expandButton) {
            expandButton.addEventListener("click", function () {
                let consignmentId = this.getAttribute("data-consignment");
                toggleDocketDetails(this, consignmentId);
            });
        }
    });
    function discardConsignment(consignmentId) {
        fetch('/market/import/discard_consignment', {
            method: "POST",
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                consignment_id: consignmentId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === "success") {
                Swal.fire({
                    title: "Discarded!",
                    text: data.message,
                    icon: "success",
                    timer: 1000,
                    showConfirmButton: false
                });
                fetchImportedData();
            } else {
                Swal.fire("Error", data.message || "Failed to discard consignment.", "error");
            }
        })
        .catch(error => {
            Swal.fire("Error", "Failed to discard consignment.", "error");
            console.error("Discard error:", error);
        });
    }
}


function updateMarketDelNoteNo(oldDelNoteNo, newDelNoteNo) {
    console.log(oldDelNoteNo, newDelNoteNo)
    return fetch("/market/import/update_market_del_note_no", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            oldDelNoteNo: oldDelNoteNo,
            newDelNoteNo: newDelNoteNo
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === "success") {
            Swal.fire({
                title: "Success",
                text: data.message,
                icon: "success",
                timer: 1000,
                showConfirmButton: false
              });
              
            fetchImportedData()
        } else {
            Swal.fire("Error", data.message, "error");
        }
    })
    .catch(error => {
        Swal.fire("Error", "Failed to update market del note no.", "error");
        console.error("Update error:", error);
    });
}


function toggleDocketDetails(button, consignmentId) {
    let row = button.closest("tr");
    let nextRow = row.nextElementSibling;

    if (nextRow && nextRow.classList.contains("docket-details")) {
        nextRow.remove();
        button.innerText = "▶";
        return;
    }
    console.log(consignmentId)
    fetch(`/market/import/get_dockets?consignment_id=${encodeURIComponent(consignmentId)}`)
        .then(response => response.json())
        .then(dockets => {
            let detailsRow = document.createElement("tr");
            detailsRow.classList.add("docket-details");

            let detailsCell = document.createElement("td");
            detailsCell.colSpan = 13;

            if (dockets.length === 0) {
                detailsCell.innerHTML = "<em>No dockets found for this consignment.</em>";
            } else {
                let detailsTable = `
                    <table class="table table-bordered mt-2">
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Qty Sold</th>
                                <th>Price</th>
                                <th>Sales Value</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${dockets.map(docket => `
                                <tr>
                                    <td>${docket.Date}</td>
                                    <td>${docket.QtySold}</td>
                                    <td>${formatCurrency(docket.Price)}</td>
                                    <td>${formatCurrency(docket.SalesValue)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                `;
                detailsCell.innerHTML = detailsTable;
            }

            detailsRow.appendChild(detailsCell);
            row.insertAdjacentElement("afterend", detailsRow);
            button.innerText = "▼";
        })
        .catch(error => {
            console.error("Error fetching docket details:", error);
            Swal.fire("Error!", "Failed to load docket details.", "error");
        });
}

function setConsignmentLinking(consignmentId, isLinking) {
    const button = Array.from(document.querySelectorAll(".view-details-btn"))
        .find(item => item.dataset.consignment === String(consignmentId));
    if (!button) return;

    button.disabled = isLinking;
    button.textContent = isLinking ? "Linking..." : "Confirm";
}

function showConsignmentDetails(consignmentId) {
    const consignmentKey = String(consignmentId);
    if (matchingConsignments.has(consignmentKey)) {
        showMatchToast({
            icon: "info",
            title: "This consignment match is already being saved.",
            timer: 3000
        });
        return;
    }

    fetch(`/market/import/get_consignment_details?consignment_id=${consignmentId}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) throw new Error(data.error);

            let {
                ImportProduct, ImportVariety, ImportClass,
                ImportMass, ImportSize, ImportQty, ImportBrand
            } = data.consignment_details;
            let matches = data.matches || [];

            function normalizeSize(value) {
                if (!value) return '';
                let v = value.toLowerCase().replace(/[-\s]/g, '');
            
                if (['xs', 'extrasmall'].includes(v)) return 'xs';
                if (['s', 'small'].includes(v)) return 's';
                if (['ms', 'mediumsmall'].includes(v)) return 'ms';
                if (['m', 'medium'].includes(v)) return 'm';
                if (['lm', 'largemedium', 'largemed', 'mediumlarge'].includes(v)) return 'lm';
                if (['l', 'large'].includes(v)) return 'l';
            
                return v; // fallback to raw normalized string if no match
            }
            

            function isMatch(value1, value2, field = "") {
                if (value1 == null || value2 == null) return false;
                let v1 = String(value1).trim().toLowerCase();
                let v2 = String(value2).trim().toLowerCase();

                if (field === 'size') {
                    return normalizeSize(v1) === normalizeSize(v2);
                }

                let num1 = parseFloat(v1.replace(/[^\d.-]/g, ""));
                let num2 = parseFloat(v2.replace(/[^\d.-]/g, ""));
                if (!isNaN(num1) && !isNaN(num2)) return num1 === num2;

                return v1 === v2;
            }

            // Score and sort matches
            let scoredMatches = matches.map(match => {
                let fields = [
                    ['LineProduct', ImportProduct],
                    ['LineVariety', ImportVariety],
                    ['LineClass', ImportClass],
                    ['LineMass', ImportMass],
                    ['LineSize', ImportSize, 'size'],
                    ['LineBrand', ImportBrand],
                    ['LineQty', ImportQty]
                ];

                let greenCount = 0;
                for (let [key, importValue, type] of fields) {
                    if (isMatch(match[key], importValue, type)) greenCount++;
                }

                let qtyMatches = isMatch(match.LineQty, ImportQty);
                return { match, greenCount, qtyMatches };
            });

            // Sort: valid qty first, then highest match score
            scoredMatches.sort((a, b) => {
                if (a.qtyMatches !== b.qtyMatches) {
                    return b.qtyMatches - a.qtyMatches;
                }
                return b.greenCount - a.greenCount;
            });

            // Build table rows
            let rowScores = [];
            let matchOptions = scoredMatches.map(({ match, greenCount, qtyMatches }) => {
                rowScores.push(greenCount);

                let fields = [
                    ['LineProduct', ImportProduct],
                    ['LineVariety', ImportVariety],
                    ['LineClass', ImportClass],
                    ['LineMass', ImportMass],
                    ['LineSize', ImportSize, 'size'],
                    ['LineBrand', ImportBrand],
                    ['LineQty', ImportQty]
                ];

                let cells = fields.map(([key, importValue, fieldType]) => {
                    let value = match[key];
                    let matched = isMatch(value, importValue, fieldType);
                    return `<td style="${matched ? 'background-color: #52eb34;' : ''}">${value}</td>`;
                }).join('');

                return `
                    <tr style="${!qtyMatches ? 'opacity: 0.5;' : ''}">
                        <td>
                            <input type="radio" name="match" value="${match.DelLineIndex}" ${!qtyMatches ? 'disabled' : ''}>
                        </td>
                        ${cells}
                    </tr>
                `;
            }).join('');

            let maxScore = Math.max(...rowScores);

            Swal.fire({
                title: `Consignment ID: ${consignmentId}`,
                html: `
                    <b>Product:</b> ${ImportProduct} <br>
                    <b>Variety:</b> ${ImportVariety} <br>
                    <b>Class:</b> ${ImportClass} <br>
                    <b>Mass:</b> ${ImportMass} kg <br>
                    <b>Size:</b> ${ImportSize} <br>
                    <b>Brand:</b> ${ImportBrand} <br>
                    <b>Quantity:</b> ${ImportQty} <br><br>

                    <table class="table table-bordered">
                        <thead>
                            <tr>
                                <th>Select</th>
                                <th>Line Product</th>
                                <th>Line Variety</th>
                                <th>Line Class</th>
                                <th>Line Mass</th>
                                <th>Line Size</th>
                                <th>Line Brand</th>
                                <th>Line Quantity</th>
                            </tr>
                        </thead>
                        <tbody>${matchOptions}</tbody>
                    </table>
                `,
                showCancelButton: true,
                width: '80%',
                confirmButtonText: "Match",
                cancelButtonText: "Close",
                preConfirm: () => {
                    let selected = document.querySelector('input[name="match"]:checked');
                    if (!selected) {
                        Swal.showValidationMessage("Please select a match.");
                        return false;
                    }

                    let selectedIndex = [...document.querySelectorAll('input[name="match"]')].findIndex(r => r === selected);
                    if (rowScores[selectedIndex] < maxScore) {
                        Swal.showValidationMessage("You did not select the best match (most green fields).");
                        return false;
                    }

                    return selected.value;
                },
            }).then(result => {
                if (!result.isConfirmed || matchingConsignments.has(consignmentKey)) return;

                matchingConsignments.add(consignmentKey);
                setConsignmentLinking(consignmentId, true);
                showMatchToast({
                    title: `Saving consignment ${consignmentId} match...`,
                    icon: "info",
                    didOpen: () => Swal.showLoading()
                });

                fetch('/market/import/match_consignment', {
                    method: "POST",
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        consignment_id: consignmentId,
                        line_id: result.value
                    })
                })
                .then(async response => {
                    const data = await response.json();
                    if (!response.ok || data.error) {
                        throw new Error(data.error || "Failed to match consignment.");
                    }
                    return data;
                })
                .then(data => {
                    showMatchToast({
                        title: "Match saved",
                        text: data.message,
                        icon: "success",
                        timer: 5000,
                        timerProgressBar: true
                    });
                    return fetchImportedData("linked");
                })
                .catch(error => {
                    console.error("Match error:", error);
                    showMatchToast({
                        title: "Match failed",
                        text: error.message || "Failed to match consignment.",
                        icon: "error",
                        timer: 7000,
                        timerProgressBar: true
                    });
                })
                .finally(() => {
                    matchingConsignments.delete(consignmentKey);
                    setConsignmentLinking(consignmentId, false);
                });
            });
        })
        .catch(error => {
            console.error("Error fetching details:", error);
            Swal.fire("Error!", error.message || "Failed to load consignment details.", "error");
        });
}



function showEditSupplierRefModal(consignmentId, currentValue) {
    Swal.fire({
        title: "Edit Market Del Note No",
        input: "text",
        inputValue: currentValue,
        showCancelButton: true,
        confirmButtonText: "Save",
        preConfirm: (newSupplierRef) => {
            if (!newSupplierRef.trim()) {
                Swal.showValidationMessage("Market Del Note No cannot be empty");
                return false;
            }
            return updateMarketDelNoteNo(currentValue, newSupplierRef);
        }
    });
}

let importedData = []; // Store fetched data for filtering

function filterTable(type) {
    let filteredData = [];

    if (type === "linked") {
        filteredData = importedData.filter(row => row.LINConsignmentIDExist === 1);
    } else if (type === "matched") {
        filteredData = importedData.filter(row => row.LINConsignmentIDExist === 0 && row.HEADelNoteNoExist === 1);
    } else if (type === "nomatch") {
        filteredData = importedData.filter(row => row.LINConsignmentIDExist === 0 && row.HEADelNoteNoExist === 0);
    }

    // Apply search filtering if needed
    if (currentSearchValue) {
        const search = currentSearchValue.toLowerCase();
        filteredData = filteredData.filter(row => {
            const ref = (row.delnoteno || "").toString().toLowerCase();
            return ref.includes(search);
        });
    }

    displayTable(filteredData);
    updateFilterButtonCounts();
}


function updateFilterButtonCounts() {
    let filtered = importedData;

    if (currentSearchValue) {
        const search = currentSearchValue.toLowerCase();
        filtered = importedData.filter(row => {
            const ref = (row.DelNoteNo || "").toString().toLowerCase();
            return ref.includes(search);
        });
    }

    const matchedCount = filtered.filter(row => row.LINConsignmentIDExist === 0 && row.HEADelNoteNoExist === 1).length;
    const linkedCount = filtered.filter(row => row.LINConsignmentIDExist === 1).length;
    const noMatchCount = filtered.filter(row => row.LINConsignmentIDExist === 0 && row.HEADelNoteNoExist === 0).length;

    document.getElementById("matchedBtn").textContent = `Matched (${matchedCount})`;
    document.getElementById("linkedBtn").textContent = `Linked (${linkedCount})`;
    document.getElementById("noMatchBtn").textContent = `No Match (${noMatchCount})`;
}

document.getElementById("searchInput").addEventListener("input", function () {
    currentSearchValue = this.value.trim();
    filterTable(currentFilterType); // or call with default filter like "all"
});
