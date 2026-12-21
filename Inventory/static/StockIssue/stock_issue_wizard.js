let selectedWarehouse = null;
let selectedWarehouseName = null;
let selectedProject = null;
let selectedProjectNames = [];
let selectedSpray = null;
let issueMode = "project"; // "project" or "spray"
let productsInWhse = [];
let projects = [];
let sprays = [];
let lines = [];
let lineIndex = 0;
let warehouses = [];
let selectedIssueDate = null;

function getUrlParams() {
  const params = {};
  window.location.search.replace(/^[?]/, '').split('&').forEach(pair => {
    if (!pair) return;
    const [key, value] = pair.split('=');
    params[decodeURIComponent(key)] = value ? decodeURIComponent(value) : '';
  });
  return params;
}

async function initializeFromUrl() {
  const params = getUrlParams();
  if (!params.execution_id) return;

  if (params.next_url) {
    window.nextUrl = params.next_url;
  }

  // Set spray mode and reload spray list
  document.getElementById('mode-spray').checked = true;
  handleModeChange();

  // Set selected spray after load
  const spraySelect = document.getElementById('spray-select');
  if (spraySelect.querySelector(`option[value="${params.execution_id}"]`)) {
    $(spraySelect).val(params.execution_id).trigger('change');
    selectedSpray = params.execution_id;
  }
  console.log(params.step)

  // Do NOT auto-advance to step 2 when prefilled via URL.
  // Prefill selections only and wait for the user to enter Issue Date and press Next.
  // (This ensures IssDate is always provided by the user on step 1.)
  return;
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadWarehouses();
  await loadProjects();
  await loadSprayExecutions();
  handleModeChange(); // Set initial visibility based on default mode

  // Default issue date to today if not already set
  try {
    const dateEl = document.getElementById('issue-date');
    if (dateEl && !dateEl.value) {
      const today = new Date();
      const yyyy = today.getFullYear();
      const mm = String(today.getMonth() + 1).padStart(2, '0');
      const dd = String(today.getDate()).padStart(2, '0');
      dateEl.value = `${yyyy}-${mm}-${dd}`;
    }
  } catch (e) { /* silent */ }

  $("#warehouse-select").select2({ placeholder: "Select warehouse", allowClear: true, width: '100%', dropdownParent: document.body });
  $("#project-select").select2({ placeholder: "Select projects", allowClear: true, width: '100%', dropdownParent: document.body });
  $("#spray-select").select2({ placeholder: "Select spray execution", allowClear: true, width: '100%', dropdownParent: document.body });

  // Event listeners
  document.querySelectorAll('input[name="issue-mode"]').forEach(radio => {
    radio.addEventListener("change", handleModeChange);
  });
  document.getElementById("step1-next").onclick = step1Next;
  document.getElementById("add-line").onclick = addLine;
  document.getElementById("step2-next").onclick = step2Next;
  document.getElementById("create-issue").onclick = submitIssue;

  document.getElementById("back-to-step-1").onclick = () => {
    document.getElementById("step-2").classList.add("hidden");
    document.getElementById("step-1").classList.remove("hidden");
  };
  document.getElementById("back-to-step-2").onclick = () => {
    document.getElementById("step-3").classList.add("hidden");
    document.getElementById("step-2").classList.remove("hidden");
  };

  await initializeFromUrl();
});

function handleModeChange() {
    issueMode = document.querySelector('input[name="issue-mode"]:checked').value;
    const warehouseContainer = document.getElementById("warehouse-select-container");
    const projectContainer = document.getElementById("project-select-container");
    const sprayContainer = document.getElementById("spray-select-container");

    if (issueMode === "project") {
        warehouseContainer.style.display = "flex";
        projectContainer.style.display = "flex";
        sprayContainer.style.display = "none";
        document.getElementById("warehouse-select").focus();
    } else {
        warehouseContainer.style.display = "none";
        projectContainer.style.display = "none";
        sprayContainer.style.display = "flex";
        document.getElementById("spray-select").focus();
    }
}

async function loadWarehouses() {
    warehouses = await request(`/inventory/fetch_warehouses`)
    .then(r => r.json())
    .then(d => {
      if (!d.success) {
        Swal.fire("Error", d.message || "Failed to load warehouses.", "error");
        return [];
      }
      return d.warehouses || [];
    });
    const select = document.getElementById('warehouse-select');
    select.innerHTML = '<option></option>';
    warehouses.forEach(w => select.insertAdjacentHTML('beforeend', `<option value="${w.id}">${w.name}</option>`));
}

async function loadProjects() {
  projects = await request(`/inventory/fetch_projects`)
    .then(r => r.json())
    .then(d => {
      if (!d.success) {
        Swal.fire("Error", d.message || "Failed to load projects.", "error");
        return [];
      }
      return d.prod_projects || [];
    });

  const select = document.getElementById('project-select');
  select.innerHTML = '<option></option>';
  projects.forEach(p => select.insertAdjacentHTML('beforeend', `<option value="${p.id}">${p.name}</option>`));
}

async function loadSprayExecutions() {
  try {
    sprays = await request(`/agri/fetch_spray_for_issue`)
      .then(r => r.json())
      .then(d => {
        if (!d.success) {
          Swal.fire("Error", d.message || "Failed to load spray executions.", "error");
          return [];
        }
        console.log(d)
        return d.executions || [];
      });
    const select = document.getElementById('spray-select');
    select.innerHTML = '<option></option>';
    sprays.forEach(s => select.insertAdjacentHTML('beforeend', `<option value="${s.execution_id}" data-warehouse="${s.warehouse_id}">${s.description} - ${s.responsible_person || 'Not Assigned'}</option>`));
  } catch (error) {
    console.error("Error loading spray executions:", error);
    sprays = [];
  }
}

async function step1Next() {
    // Ensure issue date is provided
    const dateEl = document.getElementById('issue-date');
    if (dateEl && dateEl.value) {
      // store as ISO-ish string (midnight local => toISOString keeps timezone)
      selectedIssueDate = new Date(dateEl.value);
    } else {
      // default to today
      selectedIssueDate = new Date();
    }
    if (issueMode === "project") {
        selectedWarehouse = Number($("#warehouse-select").val());
        
        if (!selectedWarehouse) {
            Swal.fire("Missing Information", "Please select a warehouse.", "warning");
            return;
        }

        selectedWarehouseName = warehouses.find(w => w.id == selectedWarehouse)?.name || `Warehouse ${selectedWarehouse}`;

        selectedProject = $("#project-select").val();
        if (!selectedProject || selectedProject.length === 0) {
            Swal.fire("Missing Information", "Please select at least one project.", "warning");
            return;
        }
        selectedProjectNames = $("#project-select").select2('data').map(d => d.text);
        productsInWhse = await request(`/inventory/fetch_products_in_warehouse?warehouse_id=${selectedWarehouse}`)
            .then(d => d.json())
            .then(d => {
              if (!d.success) {
                Swal.fire("Error", d.message || "Failed to fetch products in warehouse.", "error");
                return [];
              }
              return d.products || [];
            });

        if (!productsInWhse.length) {
            Swal.fire("No Products", "No products available in this warehouse.", "warning");
            return;
        }
    } else if (issueMode === "spray") {
        selectedSpray = $("#spray-select").val();
        if (!selectedSpray) {
            Swal.fire("Missing Information", "Please select a spray execution.", "warning");
            return;
        }
        
        // Get warehouse from spray execution data attribute
        const sprayOption = document.querySelector(`#spray-select option[value="${selectedSpray}"]`);
        console.log(sprayOption);
        selectedWarehouse = Number(sprayOption.getAttribute("data-warehouse"));
        
        if (selectedWarehouse === undefined || isNaN(selectedWarehouse)) {
            Swal.fire("Error", "Could not retrieve warehouse from spray execution.", "error");
            return;
        }

        selectedWarehouseName = warehouses.find(w => w.id == selectedWarehouse)?.name || `Warehouse ${selectedWarehouse}`;
        
        productsInWhse = await request(`/agri/fetch_products_for_spray_execution?execution_id=${selectedSpray}`)
            .then(res => res.json())
            .then(d => {
              if (!d.success) {
                Swal.fire("Error", d.message || "Failed to fetch products for spray execution.", "error");
                return [];
              }
              return d.products || [];
            });
        if (!productsInWhse || !productsInWhse.length) {
            Swal.fire("No Products", "No products available for this spray execution.", "warning");
            return;
        }
    }

    document.getElementById("ibt-lines").innerHTML = "";
    console.log("Products in warehouse:", productsInWhse);
    
    document.getElementById("step-1").classList.add("hidden");
    document.getElementById("step-2").classList.remove("hidden");

        // If spray mode, auto-populate lines from spray
    if (issueMode === "spray") {
        await populateSprayLines();
    } else {
        addLine(); // For project mode, start with one empty line
    }

}

async function populateSprayLines() {
    try {
        const response = await request(`/agri/fetch_spray_products?execution_id=${selectedSpray}`);
        const data = await response.json();
        if (!data.success){
          Swal.fire("Error", data.message || "Failed to fetch spray products.", "error");
          return;
        }
        const sprayLines = data.spray_products || [];
        
        // Create lines from spray
        sprayLines.forEach(sprayLine => {
            addLine();
            const row = document.querySelector("#ibt-lines .issue-line:last-child");
            const select = row.querySelector(".product-select");
            const qty = row.querySelector(".qty-input");
            const qtyNeededLabel = row.querySelector(".qty-needed-label");
            const uomLabel = row.querySelector(".stock-unit");
            
            // Find the product in warehouse by stock_id
            const product = productsInWhse.find(p => p.product_link === sprayLine.stock_id);
            if (product) {
                $(select).val(sprayLine.stock_id).trigger("change");
                // qty.value = sprayLine.total_qty; // Remove prefill
                qtyNeededLabel.textContent = `Qty Needed: ${parseFloat(sprayLine.total_qty - sprayLine.execution_nett_issued || 0).toFixed(2)}`;
                qtyNeededLabel.style.display = "inline";
                uomLabel.textContent = product.stocking_uom_code || "EA";
            }
        });
    } catch (error) {
        console.error("Error populating spray lines:", error);
        Swal.fire("Error", "Failed to populate lines from spray execution.", "error");
    }
}

function addLine() {
    lineIndex++;
    const lineId = `issue-line-${lineIndex}`;
    const selectId = `product-select-${lineIndex}`;

    const lineDiv = document.createElement("div");
    lineDiv.className = "issue-line";
    lineDiv.id = lineId;

    lineDiv.innerHTML = `
    <div class="product-row">

        <div class="product-select-wrapper">
            <select id="${selectId}" class="product-select">
                <option></option>
            </select>
        </div>

        <div class="product-row-bottom">

            <span class="qty-needed-label" style="display: none; font-size: 0.8rem; color: var(--secondary-text); margin-right: 8px;">Qty Needed: 0</span>

            <input type="number" class="qty-input" min="0" step="1" placeholder="Qty"/>

            <div class="uom-label stock-unit">—</div>

            <button type="button" class="issue-remove-btn" title="Remove line">
                <i class="fas fa-trash"></i>
            </button>

        </div>

    </div>
    `;

    document.getElementById("ibt-lines").appendChild(lineDiv);

    // Remove button handler
    const removeBtn = lineDiv.querySelector('.issue-remove-btn');
    removeBtn.addEventListener('click', (e) => {
        e.preventDefault();
        lineDiv.remove();
    });

    // Populate select2 dropdown
    populateProductSelect(selectId, lineDiv);
}

function populateProductSelect(selectId, lineDiv) {
    const select = document.getElementById(selectId);

    productsInWhse.forEach(p => {
        const opt = new Option(
            `${p.product_desc} (${parseFloat(p.qty_in_whse).toFixed(2)} ${p.stocking_uom_code} available)`,
            p.product_link,
            false,
            false
        );
        $(opt).data("unit", p.stocking_uom_code || "EA");
        $(opt).data("qty", p.qty_in_whse);
        select.appendChild(opt);
    });

    const $sel = $(`#${selectId}`);
    $sel.select2({
        placeholder: "Search and select a product...",
        allowClear: true,
        width: "100%",
        dropdownParent: document.body
    });

    // Force width after init (guards against hidden-parent measurement)
    $sel.next(".select2-container").css("width", "100%");

    $sel.on("select2:select", function () {
        const selected = $(this).find(":selected").data();
        lineDiv.querySelector(".stock-unit").textContent = selected.unit || "EA";
    });

    $sel.on("select2:clear", function () {
        lineDiv.querySelector(".stock-unit").textContent = "—";
    });
}

async function step2Next() {
  lines = [];
  const allLines = document.querySelectorAll("#ibt-lines .product-row");
  if (!allLines.length) { Swal.fire("No Lines", "Add at least one product line.", "warning"); return; }

  // Fetch recommended quantities if in spray mode
  let recommendedByProductId = {};
  let nettIssuedByProductId = {};
  if (issueMode === "spray") {
    try {
      const sprayRecommendedResponse = await request(`/agri/fetch_spray_products?execution_id=${selectedSpray}`);
      const sprayRecommendedData = await sprayRecommendedResponse.json();
      if (!sprayRecommendedData.success) {
        Swal.fire("Error", sprayRecommendedData.message || "Failed to fetch spray products.", "error");
        return;
      }
      (sprayRecommendedData.spray_products || []).forEach(rec => {
        recommendedByProductId[rec.stock_id] = rec.total_qty;
        nettIssuedByProductId[rec.stock_id] = rec.execution_nett_issued;
      });
    } catch (err) {
      console.error("Error fetching recommended quantities:", err);
    }
  }

  for (let row of allLines) {
    const selectEl = row.querySelector(".product-select");
    const selectedValue = $(selectEl).val();
    const qtyInput = row.querySelector(".qty-input");

    if (!selectedValue || !qtyInput.value || parseFloat(qtyInput.value) <= 0) {
      Swal.fire("Missing Input", "Please select product and enter quantity for all lines.", "warning");
      return;
    }

    const product = productsInWhse.find(p => String(p.product_link) === String(selectedValue));
    if (!product) { Swal.fire("Product Error", "Selected product not found.", "error"); return; }

    const qtyRequested = parseFloat(qtyInput.value);

    if (qtyRequested > product.qty_in_whse) {
      const canAdjust = window.FERMESYNC && Array.isArray(window.FERMESYNC.permissions) && window.FERMESYNC.permissions.includes('STOCK_ADJUSTMENT');
      const available = parseFloat(product.qty_in_whse).toFixed(2);
      const requested = parseFloat(qtyRequested).toFixed(2);
      const message = `Requested ${requested} ${product.stocking_uom_code} but only ${available} available.`;
      if (canAdjust) {
        const confirm = await Swal.fire({
          title: 'Insufficient Stock',
          text: `${message} Open stock adjustment?`,
          icon: 'warning',
          showCancelButton: true,
          confirmButtonText: 'Open stock adjustment',
          cancelButtonText: 'Cancel'
        });
        if (!confirm.isConfirmed) return;

        const adjusted = await promptStockAdjustment(product.product_link, selectedWarehouse, 'stocking');
        if (!adjusted) {
          return;
        }

        const refreshRes = await request(`/inventory/adjust_stock/qty?stock_link=${encodeURIComponent(product.product_link)}&warehouse_link=${encodeURIComponent(selectedWarehouse)}`);
        const refreshJson = await refreshRes.json();
        if (!refreshJson.success) {
          await Swal.fire('Stock Refresh Failed', refreshJson.message || 'Could not refresh stock quantity after adjustment.', 'error');
          return;
        }

        product.qty_in_whse = Number(refreshJson.qty_on_hand) || 0;
        if (qtyRequested > product.qty_in_whse) {
          await Swal.fire('Still Insufficient Stock', `Product still has only ${parseFloat(product.qty_in_whse).toFixed(2)} ${product.stocking_uom_code} available after adjustment.`, 'error');
          return;
        }
      } else {
        await Swal.fire("Insufficient Stock", `Requested quantity for ${product.product_desc} exceeds available stock (${parseFloat(product.qty_in_whse).toFixed(2)} ${product.stocking_uom_code}).`, "error");
        return;
      }
    }
    console.log(recommendedByProductId, product.product_link, recommendedByProductId[product.product_link], qtyRequested)
    lines.push({
      product_link: product.product_link,
      product_code: product.product_code,
      product_desc: product.product_desc,
      qty_in_whse: product.qty_in_whse,
      uom_id: product.stocking_uom_id,
      uom_code: product.stocking_uom_code,
      qty_issued: qtyRequested,
      qty_recommended: recommendedByProductId[product.product_link] || null,
      nett_issued: nettIssuedByProductId[product.product_link] || 0,
      project: issueMode === "project" ? selectedProject : null
    });
  }

  const box = document.getElementById("summary-box");
  const sourceLabel = issueMode === "spray" ? "Spray Execution" : "Projects";
  const sourceValue = issueMode === "spray" ? selectedSpray : selectedProjectNames.join(", ");
  
  const productItemsHtml = lines.map(l => {
    console.log(l)
    const isUnderIssued = l.qty_recommended && l.nett_issued + l.qty_issued < parseFloat(l.qty_recommended);
    console.log("isUnderIssued", l.product_desc, isUnderIssued, l.qty_recommended, l.nett_issued)
    const flagStyle = isUnderIssued ? 'background-color: #fff3cd; border-left: 4px solid #ff9800;' : '';
    const recommendedHtml = l.qty_recommended 
      ? `<span style="font-size: 0.85rem; color: var(--secondary-text); margin-left: 2rem;">Recommended: ${parseFloat(l.qty_recommended).toFixed(2)} ${l.uom_code}${isUnderIssued ? ' ⚠️ Partial' : ''}</span>`
      : '';
    const nettIssuedHtml = l.nett_issued > 0 
      ? `<span style="font-size: 0.85rem; color: var(--secondary-text); margin-left: 2rem;">Previously Issued: ${parseFloat(l.nett_issued).toFixed(2)} ${l.uom_code}</span>`
      : '';
    return `
      <div class="product-item" style="${flagStyle}">
        <div class="product-name">${l.product_desc}</div>
        <div style="display: flex; align-items: center; margin-top: 0.25rem;">
          <div class="product-qty">${parseFloat(l.qty_issued).toFixed(2)} ${l.uom_code}</div>
          ${recommendedHtml}
          ${nettIssuedHtml}
        </div>
      </div>
    `;
  }).join('');
  
  box.innerHTML = `
    <div class="summary-header">
      <div class="summary-item">
        <span class="summary-label">Warehouse:</span>
        <span class="summary-value">${selectedWarehouseName}</span>
      </div>
      <div class="summary-item">
        <span class="summary-label">${sourceLabel}:</span>
        <span class="summary-value">${sourceValue}</span>
      </div>
    </div>
    <div class="summary-products">
      <h4>Products to Issue</h4>
      <div class="products-list">
        ${productItemsHtml}
      </div>
    </div>
  `;

  document.getElementById("step-2").classList.add("hidden");
  document.getElementById("step-3").classList.remove("hidden");
}

async function promptStockAdjustment(stockLink, warehouseLink, unit = 'stocking') {
  if (!stockLink || !warehouseLink) {
    await Swal.fire('Error', 'Product and warehouse are required to adjust stock.', 'error');
    return false;
  }

  const cssPath = '/inventory/static/Adjustments/stock_adjustment.css';
  const modulePath = '/inventory/static/Adjustments/stock_adjustment_ui.js';

  const ensureCss = (href) => new Promise((resolve, reject) => {
    if (document.querySelector(`link[href^="${href}"]`)) return resolve();
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    link.onload = () => resolve();
    link.onerror = () => reject(new Error('Failed to load CSS: ' + href));
    document.head.appendChild(link);
  });

  const ensureModule = (src) => new Promise((resolve, reject) => {
    if (document.querySelector(`script[src^="${src}"]`)) return resolve();
    const script = document.createElement('script');
    script.type = 'module';
    script.src = src;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Failed to load module: ' + src));
    document.body.appendChild(script);
  });

  try {
    await ensureCss(cssPath);
    if (typeof initStockAdjustment !== 'function') {
      await ensureModule(modulePath);
    }

    const htmlRes = await request('/inventory/adjust_stock/popup');
    if (!htmlRes.ok) {
      await Swal.fire('Error', 'Unable to load stock adjustment UI.', 'error');
      return false;
    }

    const html = await htmlRes.text();
    let modal = document.getElementById('stockAdjustmentModal');
    if (!modal) {
      modal = document.createElement('div');
      modal.id = 'stockAdjustmentModal';
      Object.assign(modal.style, { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 99999 });
      const inner = document.createElement('div');
      inner.id = 'stockAdjustmentModalBody';
      Object.assign(inner.style, { background: '#fff', borderRadius: '12px', maxWidth: '920px', width: '100%', maxHeight: '90vh', overflow: 'auto', padding: '16px', boxSizing: 'border-box', position: 'relative' });
      modal.appendChild(inner);
      modal.addEventListener('click', (event) => {
        if (event.target === modal) {
          modal.remove();
        }
      });
      document.body.appendChild(modal);
    }

    const modalBody = document.getElementById('stockAdjustmentModalBody');
    if (!modalBody) {
      await Swal.fire('Error', 'Adjustment modal body not available.', 'error');
      return false;
    }

    modalBody.innerHTML = '';
    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.textContent = '×';
    Object.assign(closeButton.style, { position: 'absolute', top: '12px', right: '12px', width: '34px', height: '34px', border: 'none', borderRadius: '50%', background: '#f1f5f9', color: '#334155', fontSize: '20px', cursor: 'pointer', lineHeight: '0.9', boxShadow: '0 1px 3px rgba(0,0,0,0.12)' });
    closeButton.addEventListener('click', () => modal.remove());
    modalBody.appendChild(closeButton);

    const contentWrapper = document.createElement('div');
    Object.assign(contentWrapper.style, { paddingTop: '10px' });
    contentWrapper.innerHTML = html;
    modalBody.appendChild(contentWrapper);

    modalBody.dataset.product = stockLink;
    modalBody.dataset.warehouse = warehouseLink;
    modalBody.dataset.unit = unit;
    // compact layout for modal embedding to reduce scrolling on mobile
    modalBody.classList.add('sd-compact');

    if (typeof initStockAdjustment === 'function') {
      initStockAdjustment(modalBody);
    }

    return await new Promise((resolve) => {
      let resolved = false;
      const handler = () => {
        if (resolved) return;
        resolved = true;
        window.removeEventListener('stockAdjustment:success', handler);
        modal.remove();
        resolve(true);
      };

      const cleanup = () => {
        if (resolved) return;
        resolved = true;
        window.removeEventListener('stockAdjustment:success', handler);
        try { modal.remove(); } catch (e) {}
        resolve(false);
      };

      window.addEventListener('stockAdjustment:success', handler);
      modal.addEventListener('click', (event) => {
        if (event.target === modal) cleanup();
      });
      // also cleanup if modal is removed by close button
      closeButton.addEventListener('click', cleanup);
    });
  } catch (err) {
    console.error('Stock adjustment modal failed', err);
    await Swal.fire('Error', err.message || 'Failed to open adjustment modal.', 'error');
    return false;
  }
}

async function submitIssue() {
  const createButton = document.getElementById('create-issue');
  if (!createButton || createButton.disabled) return;
  const originalButtonText = createButton.textContent;
  createButton.disabled = true;
  createButton.textContent = 'Submitting...';
  let issueCreated = false;

  try {
    const result = await Swal.fire({
      title: 'Finalize Order',
      text: 'Could products be returned later?',
      icon: 'question',
      showDenyButton: true,
      confirmButtonText: 'Yes, returns possible',
      denyButtonText: 'No, final issue only',
      reverseButtons: true,
      customClass: { confirmButton: 'btn-success', denyButton: 'btn-danger' }
    });
    if (result.isDismissed) return;
    const orderFinal = result.isDenied === true;

    const response = await request("/inventory/create_stock_issue", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        warehouse: selectedWarehouse,
        issue_mode: issueMode,
        projects: issueMode === "project" ? selectedProject : null,
        spray_id: issueMode === "spray" ? selectedSpray : null,
        order_final: orderFinal,
        created_at: (selectedIssueDate ? new Date(selectedIssueDate).toISOString() : new Date().toISOString()),
        lines: lines.map(line => ({
          product_link: line.product_link,
          product_code: line.product_code,
          uom_id: line.uom_id,
          uom_code: line.uom_code,
          qty_to_issue: line.qty_issued,
          project: line.project
        }))
      })
    });
    const data = await response.json();

    if (!response.ok || data.success !== true) {
      await Swal.fire("Error", data.message || "Stock issue failed", "error");
      return;
    }

    issueCreated = true;
    const issueNo = data.issue_no ? `Issue ${data.issue_no}` : `Issue #${data.issue_id}`;
    await Swal.fire("Success", `${issueNo} created`, "success");
    window.location.href = window.nextUrl || '/inventory/stock_issue_summary';
  } catch (error) {
    await Swal.fire("Error", error.message || "Stock issue failed", "error");
  } finally {
    if (!issueCreated) {
      createButton.disabled = false;
      createButton.textContent = originalButtonText;
    }
  }
}
