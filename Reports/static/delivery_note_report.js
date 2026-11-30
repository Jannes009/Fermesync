(function () {
  const filters = { start_date:"", end_date:"", season:[], farm:[], crop:[], project:[], block_season:[], variety:[] };
  const palettes = {
    farm: ["#2563eb", "#dc2626", "#0891b2", "#9333ea", "#ea580c", "#059669", "#db2777", "#4f46e5", "#ca8a04", "#0f766e", "#c026d3", "#0284c7", "#65a30d", "#e11d48", "#7c3aed", "#0d9488"],
    crop: ["#166534", "#a16207", "#047857", "#b45309", "#0e7490", "#4d7c0f", "#9a3412", "#15803d", "#854e0d", "#0f766e", "#65a30d", "#c2410c", "#115e59", "#713f12", "#3f6212", "#a3a322"],
    default: ["#2563eb", "#0f766e", "#7c3aed", "#c2410c", "#be123c", "#0891b2", "#4d7c0f", "#a21caf", "#b45309", "#1d4ed8", "#047857", "#9333ea", "#9f1239", "#0369a1", "#4f46e5", "#15803d"]
  };
  const colorMaps = new Map();
  const assignedColors = new Map([["farm", new Map()], ["crop", new Map()]]);
  const charts = {};
  let refreshTimer = null;

  function generatedColor(index) {
    const hue = ((index * 137.508) % 360).toFixed(1);
    const saturation = [72, 80, 68][index % 3];
    const lightness = [42, 48, 54][index % 3];
    return `hsl(${hue} ${saturation}% ${lightness}%)`;
  }

  function categoryColor(group, value) {
    if (value == null || value === "") return "#64748b";
    const key = String(value);
    const assigned = assignedColors.get(group)?.get(key);
    if (assigned) return assigned;
    if (!colorMaps.has(group)) colorMaps.set(group, new Map());
    const colors = colorMaps.get(group);
    if (colors.has(key)) return colors.get(key);
    const palette = palettes[group] || palettes.default;
    const color = colors.size < palette.length ? palette[colors.size] : generatedColor(colors.size - palette.length);
    colors.set(key, color);
    return color;
  }

  function setAssignedColors(group, items) {
    const colors = assignedColors.get(group);
    if (!colors) return;
    colors.clear();
    (items || []).forEach(item => {
      if (/^#[0-9a-f]{6}$/i.test(String(item.colour || "").trim())) {
        colors.set(String(item.id), item.colour.trim());
      }
    });
  }

  function registerColors(group, items) {
    (items || [])
      .slice()
      .sort((left, right) => String(left.id).localeCompare(String(right.id), undefined, { numeric: true }))
      .forEach(item => categoryColor(group, item.id));
  }

  function queryParams(extra) {
    const params = new URLSearchParams();
    Object.keys(filters).forEach(key => {
      if (Array.isArray(filters[key]) && filters[key].length) params.set(key, filters[key].join(","));
      else if (!Array.isArray(filters[key]) && filters[key]) params.set(key, filters[key]);
    });
    if (extra) Object.entries(extra).forEach(([key, value]) => {
      if (Array.isArray(value)) value.forEach(item => params.append(key, item));
      else if (value !== undefined && value !== null) params.set(key, value);
    });
    return params;
  }

  async function getJson(url, extra) {
    const response = await fetch(url + (extra ? "?" + queryParams(extra) : "?" + queryParams()));
    const body = await response.text();
    let data;
    try {
      data = JSON.parse(body);
    } catch (error) {
      throw new Error(`Invalid response from ${url} (HTTP ${response.status})`);
    }
    if (!response.ok || data.success === false) {
      throw new Error(data.message || `Request failed (HTTP ${response.status})`);
    }
    return data;
  }

  function initDropdowns() {
    document.querySelectorAll(".filter-slicer").forEach(slicer => {
      const trigger = slicer.querySelector(".slicer-trigger");
      const options = slicer.querySelector(".slicer-options");
      const actions = document.createElement("div");
      actions.className = "slicer-actions";
      actions.innerHTML = `
        <button type="button" class="slicer-action" data-action="all" title="Select all options" aria-label="Select all options">
          <i class="fas fa-check-double"></i>
        </button>
        <button type="button" class="slicer-action" data-action="invert" title="Invert selection" aria-label="Invert selection">
          <i class="fas fa-right-left"></i>
        </button>`;
      options.before(actions);
      actions.addEventListener("click", event => {
        const button = event.target.closest("button[data-action]");
        if (!button) return;
        options.querySelectorAll("input[type=checkbox]").forEach(input => {
          input.checked = button.dataset.action === "all" ? true : !input.checked;
        });
        updateSlicerCount(slicer);
        updateActiveFilterCount();
        scheduleRefresh();
      });
      trigger.addEventListener("click", () => {
        const opening = !slicer.classList.contains("open");
        document.querySelectorAll(".filter-slicer.open").forEach(item => item.classList.remove("open"));
        slicer.classList.toggle("open", opening);
        if (opening) slicer.querySelector(".slicer-search").focus();
      });
      slicer.querySelector(".slicer-search").addEventListener("input", event => {
        const search = event.target.value.trim().toLocaleLowerCase();
        slicer.querySelectorAll(".slicer-option").forEach(option => {
          option.hidden = !option.dataset.label.toLocaleLowerCase().includes(search);
        });
      });
      options.addEventListener("change", () => {
        updateSlicerCount(slicer);
        updateActiveFilterCount();
        scheduleRefresh();
      });
    });
    document.addEventListener("click", event => {
      if (!event.target.closest(".filter-slicer")) document.querySelectorAll(".filter-slicer.open").forEach(item => item.classList.remove("open"));
    });
  }

  function updateSlicerCount(slicer) {
    const key = slicer.dataset.filter;
    filters[key] = Array.from(slicer.querySelectorAll(".slicer-options input:checked"))
      .map(input => input.value);
    slicer.querySelector(".slicer-count").textContent = filters[key].length ? `(${filters[key].length})` : "";
  }

  function updateActiveFilterCount() {
    const activeSlicers = Array.from(document.querySelectorAll(".filter-slicer"))
      .filter(slicer => slicer.querySelector(".slicer-options input:checked")).length;
    const activeDates = ["startDate", "endDate"].filter(id => document.getElementById(id).value).length;
    document.getElementById("activeFilterCount").textContent =
      activeSlicers + activeDates ? `(${activeSlicers + activeDates} active)` : "";
  }

  function populate(key, items) {
    const container = document.getElementById({
      season:"seasonOptions", farm:"farmOptions", crop:"cropOptions", project:"projectOptions",
      block_season:"blockSeasonOptions", variety:"varietyOptions"
    }[key]);
    if (!container) return;
    container.innerHTML = "";
    items.forEach(item => {
      const label = document.createElement("label");
      label.className = "slicer-option";
      label.dataset.label = String(item.label);
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.value = item.id;
      checkbox.checked = filters[key].map(String).includes(String(item.id));
      const swatch = document.createElement("span");
      swatch.className = "slicer-color-swatch";
      swatch.style.backgroundColor = categoryColor(key, item.id);
      const text = document.createElement("span");
      text.textContent = item.label;
      label.append(checkbox, swatch, text);
      container.appendChild(label);
    });
    updateSlicerCount(container.closest(".filter-slicer"));
  }

  async function loadFilterOptions() {
    const data = await getJson("/reports/api/delivery-note-report/filters");
    setAssignedColors("farm", data.farms);
    setAssignedColors("crop", data.crops);
    [
      ["season", data.seasons],
      ["farm", data.farms],
      ["crop", data.crops],
      ["project", data.projects],
      ["block_season", data.block_seasons],
      ["variety", data.varieties]
    ].forEach(([key, items]) => {
      registerColors(key, items || []);
    });
    populate("season", data.seasons || []);
    populate("farm", data.farms || []);
    populate("crop", data.crops || []);
    populate("project", data.projects || []);
    populate("block_season", data.block_seasons || []);
    populate("variety", data.varieties || []);
  }

  function scheduleRefresh() {
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(refreshAll, 300);
  }

  function formatKg(value) {
    return value == null ? "-" : Number(value).toLocaleString(undefined, {maximumFractionDigits:1}) + " kg";
  }

  function formatCurrency(value) {
    return value == null ? "-" : "R " + Number(value).toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2});
  }

  async function loadKpis() {
    const data = await getJson("/reports/api/delivery-note-report/kpis");
    document.getElementById("kpiDelivered").textContent = formatKg(data.total_delivered_kg);
    document.getElementById("kpiYield").textContent = data.yield_per_hectare == null ? "-" : Number(data.yield_per_hectare).toLocaleString(undefined,{maximumFractionDigits:1}) + " kg/ha";
    document.getElementById("kpiChemical").textContent = formatCurrency(data.total_chemical_expenditure);
    document.getElementById("kpiChemicalKg").textContent = data.chemical_expenditure_per_kg == null ? "-" : "R " + Number(data.chemical_expenditure_per_kg).toLocaleString(undefined,{minimumFractionDigits:2, maximumFractionDigits:4}) + "/kg";
  }

  function destroyChart(id) {
    if (charts[id]) { charts[id].destroy(); delete charts[id]; }
  }

  async function loadProduction() {
    const group = document.getElementById("productionGroup").value;
    const quantity = document.getElementById("productionQuantity").value;
    const display = document.getElementById("productionDisplay").value;
    const percentage = document.getElementById("productionPercentage").value;
    const data = await getJson("/reports/api/delivery-note-report/production", {group_by:group,quantity,display,percentage});
    destroyChart("production");
    const empty = document.getElementById("productionEmpty");
    empty.textContent = data.items && data.items.length ? "" : "No production data";
    if (!data.items || !data.items.length) return;
    const unit = percentage === "true" ? "%" : (display === "per_hectare" ? "kg/ha" : "kg");
    charts.production = new Chart(document.getElementById("productionChart"), {
      type:"bar",
      data:{labels:data.items.map(item => item.label),datasets:[{label:unit,data:data.items.map(item => item.value),backgroundColor:data.items.map(item => categoryColor(group,item.key)),borderRadius:3}]},
      options:{indexAxis:"y",responsive:true,maintainAspectRatio:false,plugins:{tooltip:{callbacks:{label(context){const item=data.items[context.dataIndex];return percentage==="true" ? context.parsed.x.toFixed(1)+"%" : context.parsed.x.toLocaleString()+ " "+unit+(item.quantity_kg != null ? " ("+item.quantity_kg.toLocaleString()+" kg)" : "");}}}},scales:{x:{beginAtZero:true,title:{display:true,text:unit}}}}
    });
  }

  async function loadChemical() {
    const mode = document.getElementById("chemicalMode").value;
    const data = await getJson("/reports/api/delivery-note-report/chemical-efficiency");
    destroyChart("chemical");
    const empty = document.getElementById("chemicalEmpty");
    empty.textContent = data.items && data.items.length ? "" : "No project data";
    if (!data.items || !data.items.length) return;
    const efficiency = mode === "efficiency";
    const points = data.items.filter(item => efficiency ? item.hectares > 0 && item.delivered_kg >= 0 : item.delivered_kg >= 0);
    const dataset = {
      label: "BlockSeasons",
      data: points.map(item => ({
        x: efficiency ? (item.chemical_per_kg || 0) : item.chemical_cost,
        y: efficiency ? (item.yield_per_hectare || 0) : item.delivered_kg,
        r: Math.max(4, Math.min(18, Math.sqrt(item.hectares || 0) * 2)),
        blockSeason: item.block_season_id,
        project: item.project,
        farm: item.farm,
        crop: item.crop,
        variety: item.variety,
        season: item.season,
        hectares: item.hectares,
        chemicalCost: item.chemical_cost,
        delivered: item.delivered_kg,
        yieldPerHa: item.yield_per_hectare,
        chemicalPerKg: item.chemical_per_kg
      }))
    };
    charts.chemical = new Chart(document.getElementById("chemicalChart"), {
      type: "scatter",
      data: { datasets: [dataset] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: {
            callbacks: {
              label(context) {
                const point = context.raw;
                return [
                  point.project || "Project not specified",
                  `${point.crop || "Crop not specified"} · ${point.variety || "Variety not specified"}`,
                  `${point.hectares || 0} ha · ${Number(point.delivered || 0).toLocaleString()} kg`,
                  `Chemical R ${Number(point.chemicalCost || 0).toLocaleString()}`
                ];
              }
            }
          }
        },
        scales: {
          x: {
            title: {
              display: true,
              text: efficiency ? "Chemical expenditure per kg" : "Chemical expenditure"
            }
          },
          y: {
            title: {
              display: true,
              text: efficiency ? "Yield per hectare (kg)" : "Delivered kg"
            }
          }
        }
      }
    });
    charts.chemical.canvas.onclick = event => {
      const points = charts.chemical.getElementsAtEventForMode(event, "nearest", {intersect:true}, true);
      if (points.length) openProject(charts.chemical.data.datasets[0].data[points[0].index].blockSeason);
    };
  }

  async function loadTime() {
    const interval = document.getElementById("timeInterval").value;
    const cumulative = document.getElementById("timeCumulative").value;
    const groupBy = document.getElementById("timeGroup").value;
    const series = Array.from(document.querySelectorAll(".series-selector input:checked")).map(option => option.value);
    const data = await getJson("/reports/api/delivery-note-report/time-series", {interval,cumulative,series,group_by:groupBy});
    destroyChart("time");
    const empty = document.getElementById("timeEmpty");
    empty.textContent = data.labels && data.labels.length ? "" : "No time-series data";
    const intervalLabel = interval.charAt(0).toUpperCase() + interval.slice(1);
    const groupLabel = document.querySelector(`.group-tile[data-target="timeGroup"][data-value="${groupBy}"] span`).textContent;
    document.getElementById("timeSubtitle").textContent =
      `${intervalLabel} quantities${groupBy === "none" ? "" : ` by ${groupLabel}`}`;
    if (!data.labels || !data.labels.length) return;
    const seriesColours = {delivered:"#2f6f4e",sold:"#3973ac",invoiced:"#a56a25"};
    const seriesDashes = {delivered:[],sold:[6,3],invoiced:[2,3]};
    charts.time = new Chart(document.getElementById("timeChart"), {
      type:"line",
      data:{labels:data.labels,datasets:data.datasets.map(dataset=>{
        const colour = groupBy === "none" ? seriesColours[dataset.series] : categoryColor(groupBy,dataset.group_key);
        return {label:dataset.name,data:dataset.data,borderColor:colour,backgroundColor:colour,borderDash:seriesDashes[dataset.series],fill:false,tension:.2};
      })},
      options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:true}},scales:{y:{beginAtZero:true,title:{display:true,text:"kg"}},x:{title:{display:true,text:interval==="weekly"?"ISO week":interval}}}}
    });
  }

  async function openProject(id) {
    const modal = document.getElementById("projectModal");
    modal.classList.add("open");
    document.getElementById("projectModalTitle").textContent = "Loading project...";
    try {
      const data = await getJson("/reports/api/delivery-note-report/project/" + id);
      document.getElementById("projectModalTitle").textContent = data.project || "Project detail";
      document.getElementById("projectModalSubtitle").textContent = `${data.farm || "Farm not specified"} · ${data.crop || "Crop not specified"} · ${data.variety || "Variety not specified"} · Season ${data.season || "-"}`;
      const metrics = [
        ["Hectares", Number(data.hectares||0).toLocaleString()+" ha"],["Delivered",formatKg(data.delivered_kg)],
        ["Sold",formatKg(data.sold_kg)],["Invoiced",formatKg(data.invoiced_kg)],["Destroyed",formatKg(data.destroyed_kg)],
        ["Yield / ha",data.yield_per_hectare==null?"-":Number(data.yield_per_hectare).toLocaleString()+ " kg/ha"],
        ["Chemical cost",formatCurrency(data.chemical_cost)],["Chemical / kg",data.chemical_per_kg==null?"-":"R "+Number(data.chemical_per_kg).toLocaleString()],
        ["Gross sales",formatCurrency(data.gross_sales)],["Nett sales",formatCurrency(data.nett_sales)]
      ];
      document.getElementById("projectModalSummary").innerHTML = metrics.map(([label,value])=>`<article class="drilldown-metric"><span>${label}</span><strong>${value}</strong></article>`).join("");
    } catch (error) {
      document.getElementById("projectModalSummary").innerHTML = `<div class="drilldown-status drilldown-status-error">${error.message}</div>`;
    }
  }

  async function refreshAll() {
    document.getElementById("exportExcel").href = "/reports/api/delivery-note-report/export?" + queryParams();
    const tasks = [
      ["KPIs", loadKpis, null],
      ["Production chart", loadProduction, "productionEmpty"],
      ["Chemical efficiency chart", loadChemical, "chemicalEmpty"],
      ["Yield-over-time chart", loadTime, "timeEmpty"]
    ];
    const status = document.getElementById("reportLoadStatus");
    status.textContent = "Loading report data...";
    ["productionEmpty", "chemicalEmpty", "timeEmpty"].forEach(id => {
      document.getElementById(id).textContent = "Loading...";
    });
    const errors = [];
    try {
      await loadFilterOptions();
    } catch (error) {
      errors.push(`Filters: ${error.message}`);
    }
    let remaining = tasks.length;
    await Promise.all(tasks.map(async ([name, task, errorTarget]) => {
      try {
        await task();
      } catch (error) {
        const message = `${name}: ${error.message}`;
        errors.push(message);
        if (errorTarget) {
          document.getElementById(errorTarget).textContent = `Unable to load: ${error.message}`;
        }
      } finally {
        remaining -= 1;
        status.textContent = errors.length
          ? `Loading ${remaining} more report sections. ${errors.join(" · ")}`
          : remaining
            ? `Loading ${remaining} more report sections...`
            : "Report data loaded.";
      }
    }));
  }

  document.getElementById("clearFilters").addEventListener("click", () => {
    Object.keys(filters).forEach(key => filters[key] = Array.isArray(filters[key]) ? [] : "");
    document.querySelectorAll(".filter-slicer input").forEach(input => input.checked=false);
    document.querySelectorAll(".filter-slicer").forEach(updateSlicerCount);
    document.getElementById("startDate").value="";
    document.getElementById("endDate").value="";
    updateActiveFilterCount();
    scheduleRefresh();
  });
  ["startDate","endDate"].forEach(id=>document.getElementById(id).addEventListener("change",()=>{
    filters[id==="startDate"?"start_date":"end_date"]=document.getElementById(id).value;
    updateActiveFilterCount();
    scheduleRefresh();
  }));
  document.getElementById("filterCollapse").addEventListener("click", event => {
    const grid = document.getElementById("filterGrid");
    grid.classList.toggle("collapsed");
    event.currentTarget.setAttribute("aria-expanded", String(!grid.classList.contains("collapsed")));
  });
  document.querySelectorAll(".segmented").forEach(group => {
    group.addEventListener("click", event => {
      const button = event.target.closest("button[data-value]");
      if (!button) return;
      group.querySelectorAll("button").forEach(item => item.classList.toggle("active", item === button));
      const target = group.dataset.target;
      document.getElementById(target).value = button.dataset.value;
      if (target.startsWith("production")) loadProduction();
      else if (target === "chemicalMode") loadChemical();
      else if (target === "timeCumulative") loadTime();
    });
  });
  document.querySelectorAll(".interval-option").forEach(button => {
    button.addEventListener("click", () => {
      const target = document.getElementById(button.dataset.target);
      if (target.value === button.dataset.value) return;
      target.value = button.dataset.value;
      button.closest(".interval-selector").querySelectorAll(".interval-option").forEach(option => {
        const selected = option === button;
        option.classList.toggle("active", selected);
        option.setAttribute("aria-pressed", String(selected));
      });
      loadTime();
    });
  });
  document.querySelectorAll(".group-tile").forEach(button => {
    button.addEventListener("click", () => {
      const target = document.getElementById(button.dataset.target);
      if (target.value === button.dataset.value) return;
      target.value = button.dataset.value;
      button.closest(".group-tile-list").querySelectorAll(".group-tile").forEach(option => {
        const selected = option === button;
        option.classList.toggle("active", selected);
        option.setAttribute("aria-pressed", String(selected));
      });
      if (button.dataset.target === "productionGroup") loadProduction();
      else if (button.dataset.target === "timeGroup") loadTime();
    });
  });
  document.querySelectorAll(".series-selector input").forEach(input => input.addEventListener("change", loadTime));
  document.getElementById("projectModalClose").addEventListener("click",()=>document.getElementById("projectModal").classList.remove("open"));
  document.getElementById("projectModal").addEventListener("click",event=>{if(event.target.id==="projectModal")event.currentTarget.classList.remove("open");});
  initDropdowns();
  refreshAll();
})();
