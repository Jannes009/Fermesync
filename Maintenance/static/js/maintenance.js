(function () {
  const context = window.MaintenanceContext;
  const apiBase = `/maintenance/api/${context.activeModule}`;
  let loaded = new Set();
  const uiState = {
    activeSection: 'block-seasons',
    editingRow: null
  };
  let blockSeasonRows = [];
  let blockSeasonOptions = null;
  let blockSeasonView = 'current';
  let farmRows = [];
  const blockSeasonFilters = { search: '', project: '', farm: '', crop: '', year: '' };

  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[ch]));
  }

  async function jsonFetch(url, options) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.message || 'Request failed');
    return data;
  }

  function table(headers, rows) {
    return `<div class="maintenance-table-wrap"><table class="maintenance-table"><thead><tr>${headers.map(h => `<th>${escapeHtml(h)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  }

  function farmRowMarkup(farm) {
    return `
      <tr data-farm-id="${escapeHtml(farm.IdFarm)}">
        <td class="farm-table-id">${escapeHtml(farm.IdFarm)}</td>
        <td><span class="farm-identity"><span class="farm-icon" data-farm-icon style="background:${safeColour(farm.FarmColour, '#2E7D32')}"><i class="fas fa-tractor" aria-hidden="true"></i></span><strong class="row-view-value" data-row-display="farm_name">${escapeHtml(farm.FarmName)}</strong>${context.canEditAgri ? `<input class="maintenance-inline-input row-edit-field" style="width:180px" data-row-field="farm_name" data-farm-name value="${escapeHtml(farm.FarmName)}" required>` : ''}</span></td>
        <td><span class="row-view-value" data-row-display="colour">${escapeHtml(farm.FarmColour || '—')}</span>${context.canEditAgri ? `<input class="row-edit-field" type="color" data-row-field="colour" data-farm-colour value="${safeColour(farm.FarmColour, '#2E7D32')}" aria-label="Farm colour">` : ''}</td>
        <td>${context.canEditAgri ? '<button class="maintenance-btn" data-row-edit>Edit</button><span class="maintenance-actions row-edit-buttons"><button class="maintenance-btn primary" data-row-save>Save</button><button class="maintenance-btn" data-row-cancel>Cancel</button></span>' : ''}</td>
      </tr>`;
  }

  function appendFarmOption(select, farm) {
    const existing = [...select.options].find(option => option.value === String(farm.IdFarm));
    if (existing) {
      existing.textContent = farm.FarmName;
      return;
    }
    select.add(new Option(farm.FarmName, farm.IdFarm));
  }

  function addFarmToDependentOptions(farm) {
    if (blockSeasonOptions) {
      const option = blockSeasonOptions.farms.find(item => String(item.id) === String(farm.IdFarm));
      if (option) option.name = farm.FarmName;
      else blockSeasonOptions.farms.push({ id: farm.IdFarm, name: farm.FarmName });
      blockSeasonOptions.farms.sort((left, right) => left.name.localeCompare(right.name));
    }
    document.querySelectorAll('#spray-method-form select[name="farm_id"], [data-method-farm]').forEach(select => appendFarmOption(select, farm));
    document.querySelectorAll('#person-form .people-farm-list, #people-content tr[data-person-id] .people-farm-list').forEach(list => {
      const rowControl = Boolean(list.closest('tr'));
      const existing = [...list.querySelectorAll('input[type="checkbox"]')]
        .find(input => input.value === String(farm.IdFarm));
      if (existing) {
        existing.closest('label').lastChild.textContent = ` ${farm.FarmName}`;
        return;
      }
      const label = document.createElement('label');
      label.innerHTML = `<input type="checkbox" value="${escapeHtml(farm.IdFarm)}" ${rowControl ? 'data-row-field="farm_ids"' : ''}> ${escapeHtml(farm.FarmName)}`;
      list.appendChild(label);
      const row = list.closest('tr');
      if (row && uiState.editingRow && uiState.editingRow.section === 'people'
        && uiState.editingRow.id === row.dataset.personId) {
        uiState.editingRow.snapshot.push({
          field: label.querySelector('input'),
          value: String(farm.IdFarm),
          checked: false
        });
      }
    });
  }

  function bindInlineRowEditing(container, sectionKey, save) {
    if (container.dataset.inlineEditBound) return;
    container.dataset.inlineEditBound = 'true';
    container.addEventListener('click', async event => {
      const button = event.target.closest('[data-row-edit], [data-row-save], [data-row-cancel]');
      if (!button) return;
      const row = button.closest('tr');
      if (!row) return;
      if (button.hasAttribute('data-row-edit')) {
        if (uiState.editingRow) return;
        row.classList.add('is-editing');
        const snapshot = [...row.querySelectorAll(
          'input.row-edit-field, select.row-edit-field, .row-edit-field input, .row-edit-field select'
        )].map(field => ({ field, value: field.value, checked: field.checked }));
        uiState.editingRow = {
          section: sectionKey,
          id: row.dataset.farmId || row.dataset.agentId || row.dataset.methodId || row.dataset.personId,
          snapshot
        };
        container.querySelectorAll('[data-row-edit]').forEach(editButton => {
          editButton.disabled = editButton !== button;
        });
        return;
      }
      if (button.hasAttribute('data-row-cancel')) {
        (uiState.editingRow?.snapshot || []).forEach(item => {
          item.field.value = item.value;
          if (item.field.type === 'checkbox') item.field.checked = item.checked;
        });
        row.classList.remove('is-editing');
        uiState.editingRow = null;
        container.querySelectorAll('[data-row-edit]').forEach(editButton => { editButton.disabled = false; });
        return;
      }
      const invalidField = [...row.querySelectorAll(
        'input.row-edit-field, select.row-edit-field, .row-edit-field input, .row-edit-field select'
      )].find(field => !field.checkValidity());
      if (invalidField) {
        invalidField.reportValidity();
        return;
      }
      button.disabled = true;
      const originalLabel = button.textContent;
      button.textContent = 'Saving…';
      try {
        await save(row);
        syncRowDisplay(row);
        button.disabled = false;
        button.textContent = originalLabel;
        row.classList.remove('is-editing');
        uiState.editingRow = null;
        container.querySelectorAll('[data-row-edit]').forEach(editButton => { editButton.disabled = false; });
        Swal.fire({toast:true,position:'top-end',icon:'success',title:'Changes saved',showConfirmButton:false,timer:1600});
      } catch (error) {
        button.disabled = false;
        button.textContent = originalLabel;
        Swal.fire('Update failed', error.message, 'error');
      }
    });
  }

  function syncRowDisplay(row) {
    const fields = [...new Set([...row.querySelectorAll('[data-row-field]')].map(field => field.dataset.rowField))];
    fields.forEach(key => {
      const controls = [...row.querySelectorAll(`[data-row-field="${key}"]`)];
      const display = row.querySelector(`[data-row-display="${key}"]`);
      if (!display || !controls.length) return;
      if (key === 'farm_ids') {
        display.textContent = controls
          .filter(control => control.checked)
          .map(control => control.closest('label').textContent.trim())
          .join(', ') || '—';
        return;
      }
      const control = controls[0];
      if (control.type === 'checkbox') {
        display.textContent = control.checked ? 'Yes' : 'No';
      } else if (control.tagName === 'SELECT') {
        display.textContent = control.selectedOptions[0]?.textContent || '—';
      } else {
        display.textContent = control.value || '—';
      }
      if (key === 'colour') {
        const icon = row.querySelector('[data-farm-icon]');
        if (icon) icon.style.backgroundColor = control.value;
      }
    });
  }
  function optionsMarkup(options, id, selected, placeholder) {
    const items = options || [];
    const selectedValue = selected == null ? '' : String(selected);
    const hasSelection = selectedValue !== '' && items.some(option => String(option[id]) === selectedValue);
    const placeholderOption = placeholder
      ? `<option value="" ${hasSelection ? '' : 'selected'} disabled>${escapeHtml(placeholder)}</option>`
      : '';
    return placeholderOption + items.map(option => `<option value="${escapeHtml(option[id])}" ${hasSelection && String(option[id]) === selectedValue ? 'selected' : ''}>${escapeHtml(option.name || option.code || '')}</option>`).join('');
  }

  function safeColour(value, fallback) {
    return /^#[0-9a-f]{6}$/i.test(String(value || '')) ? value : fallback;
  }

  function switchMarkup(name, label, checked) {
    const id = `maintenance-switch-${name}`;
    return `
      <label class="maintenance-switch-label" for="${id}">
        <span class="maintenance-switch-control">
          <input type="checkbox" id="${id}" name="${name}" ${checked ? 'checked' : ''}>
          <span class="maintenance-switch-track" aria-hidden="true"></span>
        </span>
        <span>${label}</span>
        <span class="maintenance-switch-state" data-switch-state>${checked ? 'On' : 'Off'}</span>
      </label>`;
  }

  function syncSwitchState(input) {
    const state = input.closest('.maintenance-switch-label')?.querySelector('[data-switch-state]');
    if (state) state.textContent = input.checked ? 'On' : 'Off';
  }

  function closeModal() {
    document.querySelector('.maintenance-modal-backdrop')?.remove();
  }

  function openBlockSeasonModal(season, optionData) {
    const sprayOptions = (optionData.spray_methods || []).filter(method => !season || !season.BSFarmId || String(method.farm_id) === String(season.BSFarmId));
    const backdrop = document.createElement('div');
    backdrop.className = 'maintenance-modal-backdrop';
    backdrop.innerHTML = `
      <div class="maintenance-modal" role="dialog" aria-modal="true" aria-label="${season ? 'Edit' : 'Create'} Block Season">
        <div class="maintenance-modal-header"><h2>${season ? 'Edit Block Season' : 'Create Block Season'}</h2><button type="button" class="maintenance-modal-close" aria-label="Close">&times;</button></div>
        <form id="block-season-form">
          <div class="maintenance-form-sections">
            <section class="maintenance-form-section identification" data-block-identification>
              <h3>Block Identification</h3>
              <p class="block-season-identity-lock" data-identification-lock hidden role="status">This Block Season is in use. Existing identification values are locked; blank fields can be completed.</p>
              <div class="maintenance-section-grid">
                <label>Evolution project<select name="project_id" required>${optionsMarkup(optionData.projects, 'id', season?.BSProjectId, 'Select a project')}</select></label>
                <label>Season year<input name="season_year" type="number" min="1900" max="2200" value="${escapeHtml(season ? season.BSSeasonYear ?? '' : new Date().getFullYear())}" required></label>
                <label>Farm<select name="farm_id" required>${optionsMarkup(optionData.farms, 'id', season?.BSFarmId, 'Select a farm')}</select></label>
                <label>Field / block allocation<select name="field_id" required>${optionsMarkup(optionData.fields, 'id', season?.BSFieldId, 'Select a field / block')}</select></label>
                <label>Block number<input name="block_no" value="${escapeHtml(season?.BSBlockNo ?? '')}" required></label>
                <label>Warehouse<select name="warehouse_id" required>${optionsMarkup(optionData.warehouses, 'id', season?.BSWhseId, 'Select a warehouse')}</select></label>
                <label>Crop<select name="crop_id" required>${optionsMarkup(optionData.crops.map(c => ({id:c.id,name:c.code || c.name})), 'id', season?.BSCropId, 'Select a crop')}</select></label>
                <label>Variety<select name="variety_id" required>${optionsMarkup(optionData.varieties, 'id', season?.BSVarietyId, 'Select a variety')}</select></label>
              </div>
            </section>
            <section class="maintenance-form-section production">
              <h3>Production Details</h3>
              <div class="maintenance-section-grid production-grid">
                <label>Hectares<input name="ha" type="number" min="0.01" step="0.01" value="${escapeHtml(season?.BSHa ?? '')}" required></label>
                <label>Planting date<input name="plant_date" type="date" value="${escapeHtml(season?.BSPlantDate ? String(season.BSPlantDate).slice(0,10) : '')}"></label>
                <label>Harvest date<input name="harvest_date" type="date" value="${escapeHtml(season?.BSHarvestDate ? String(season.BSHarvestDate).slice(0,10) : '')}"></label>
                <label>80% petal fall<input name="petal_fall_date" type="date" value="${escapeHtml(season?.BS80PercPetalFallDate ? String(season.BS80PercPetalFallDate).slice(0,10) : '')}"></label>
              </div>
            </section>
            <section class="maintenance-form-section availability">
              <h3>Operational Availability</h3>
              <div class="availability-parent">
                <div><strong>BlockSeason status</strong><p>Active BlockSeasons can receive new operational records.</p></div>
                ${switchMarkup('is_active', 'Active', !season || Boolean(season.BSIsActive))}
              </div>
              <div class="availability-permissions" data-permissions-panel>
                <p class="availability-permissions-title">Operational permissions</p>
                <div class="availability-permission-row">${switchMarkup('allow_spray_instructions', 'Allow new spray instructions', !season || Boolean(season.BSAllowSprayInstructions))}</div>
                <div class="availability-permission-row">${switchMarkup('allow_delivery_notes', 'Allow new delivery notes', !season || Boolean(season.BSAllowDeliveryNotes))}</div>
                <p class="availability-disabled-note" data-inactive-note hidden>Enable this BlockSeason to configure operational permissions.</p>
              </div>
            </section>
            <section class="maintenance-form-section agricultural">
              <h3>Agricultural Settings</h3>
              <div class="maintenance-section-grid">
                <label>Default spray method<select name="default_spray_method_id"><option value="">None</option>${optionsMarkup(sprayOptions, 'id', season?.BSDefaultSprayMethodId)}</select></label>
                <label>Default dose<input name="default_dose" type="number" step="0.01" value="${escapeHtml(season?.BSDefaultDose ?? '')}"></label>
                <label>Water per hectare<input name="default_water_per_ha" type="number" min="0" step="0.01" value="${escapeHtml(season?.BSDefaultWaterPerHa ?? '')}"></label>
                <label>Water per tank<input name="default_water_per_tank" type="number" min="0" step="0.01" value="${escapeHtml(season?.BSDefaultWaterPerTank ?? '')}"></label>
                <label>Project manager<input name="project_manager" value="${escapeHtml(season?.BSProjectManager || '')}"></label>
                <label>Agriculturist<input name="agriculturist" value="${escapeHtml(season?.BSAgriculturist || '')}"></label>
              </div>
            </section>
          </div>
          <div class="maintenance-modal-footer"><button type="button" class="maintenance-btn maintenance-modal-cancel">Cancel</button><button type="submit" class="maintenance-btn primary" data-save-blockseason>${season ? 'Save changes' : 'Create Block Season'}</button></div>
        </form>
      </div>`;
    document.body.appendChild(backdrop);
    backdrop.querySelector('.maintenance-modal-close').addEventListener('click', closeModal);
    backdrop.querySelector('.maintenance-modal-cancel').addEventListener('click', closeModal);
    backdrop.addEventListener('click', event => { if (event.target === backdrop) closeModal(); });

    const form = backdrop.querySelector('#block-season-form');
    const farmSelect = form.querySelector('[name="farm_id"]');
    const spraySelect = form.querySelector('[name="default_spray_method_id"]');
    const identityLocked = Boolean(season?.BSHasOperationalRecords);
    const identificationSection = form.querySelector('[data-block-identification]');
    const existingIdentity = {
      project_id:season?.BSProjectId,
      season_year:season?.BSSeasonYear,
      farm_id:season?.BSFarmId,
      field_id:season?.BSFieldId,
      block_no:season?.BSBlockNo,
      warehouse_id:season?.BSWhseId,
      crop_id:season?.BSCropId,
      variety_id:season?.BSVarietyId
    };
    identificationSection.querySelectorAll('input, select').forEach(input => {
      const value = existingIdentity[input.name];
      input.disabled = identityLocked && value !== null && value !== undefined && String(value).trim() !== '';
    });
    identificationSection.querySelector('[data-identification-lock]').hidden = !identityLocked;
    const activeInput = form.querySelector('[name="is_active"]');
    const permissionInputs = [
      form.querySelector('[name="allow_spray_instructions"]'),
      form.querySelector('[name="allow_delivery_notes"]')
    ];
    const permissionPanel = form.querySelector('[data-permissions-panel]');
    const inactiveNote = form.querySelector('[data-inactive-note]');
    const syncAvailability = () => {
      const active = activeInput.checked;
      permissionPanel.classList.toggle('is-disabled', !active);
      permissionInputs.forEach(input => { input.disabled = !active; });
      inactiveNote.hidden = active;
      [activeInput, ...permissionInputs].forEach(syncSwitchState);
    };
    form.querySelectorAll('.maintenance-switch-control input').forEach(input => {
      input.addEventListener('change', () => {
        syncSwitchState(input);
        if (input === activeInput) syncAvailability();
      });
    });
    syncAvailability();
    farmSelect.addEventListener('change', () => {
      const farmId = farmSelect.value;
      spraySelect.innerHTML = '<option value="">None</option>' + optionsMarkup((optionData.spray_methods || []).filter(method => String(method.farm_id) === String(farmId)), 'id', '');
    });
    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      const submit = form.querySelector('[data-save-blockseason]');
      if (submit.disabled) return;
      const data = Object.fromEntries(new FormData(form).entries());
      if (identityLocked) {
        Object.entries(existingIdentity).forEach(([key, value]) => {
          if (value !== null && value !== undefined && String(value).trim() !== '') data[key] = value;
        });
      }
      data.is_active = activeInput.checked;
      data.allow_spray_instructions = permissionInputs[0].checked;
      data.allow_delivery_notes = permissionInputs[1].checked;
      for (const key of ['project_id','season_year','farm_id','field_id','warehouse_id','crop_id','variety_id','ha','plant_date','default_spray_method_id','default_dose','default_water_per_ha','default_water_per_tank','harvest_date','petal_fall_date']) {
        if (data[key] === '') delete data[key];
      }
      const originalLabel = submit.textContent;
      submit.disabled = true;
      submit.textContent = 'Saving…';
      try {
        const result = await jsonFetch(season ? `${apiBase}/block-seasons/${season.IdBlockSeason}` : `${apiBase}/block-seasons`, {
          method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
        });
        upsertBlockSeason(result.season);
        closeModal();
        Swal.fire({toast:true,position:'top-end',icon:'success',title:season ? 'Block Season updated' : 'Block Season created',showConfirmButton:false,timer:1600});
      } catch (error) {
        submit.disabled = false;
        submit.textContent = originalLabel;
        Swal.fire('Unable to save', error.message, 'error');
      }
    });
  }

  async function loadBlockSeasons() {
    const el = document.getElementById('block-seasons-content');
    el.innerHTML = '<div class="maintenance-loading">Loading Block Seasons...</div>';
    try {
      const [rows, optionData] = await Promise.all([
        jsonFetch(`${apiBase}/block-seasons`),
        context.canEditAgri ? jsonFetch(`${apiBase}/block-seasons/options`) : Promise.resolve(null)
      ]);
      blockSeasonRows = rows;
      blockSeasonOptions = optionData;
      const heading = document.querySelector('#section-block-seasons .maintenance-section-heading');
      if (context.canEditAgri && !heading.querySelector('[data-add-block-season]')) {
        heading.insertAdjacentHTML('beforeend', '<button type="button" class="maintenance-btn primary" data-add-block-season><i class="fas fa-plus"></i> New Block Season</button>');
        heading.querySelector('[data-add-block-season]').addEventListener('click', () => openBlockSeasonModal(null, blockSeasonOptions));
      }
      renderBlockSeasons();
    } catch (error) {
      el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`;
    }
  }

  function renderBlockSeasons() {
    const el = document.getElementById('block-seasons-content');
    const rows = blockSeasonRows;
    const filteredRows = rows.filter(blockSeasonMatchesFilters);
    const activeRows = rows.filter(row => Boolean(row.BSIsActive));
    const archivedRows = rows.filter(row => !row.BSIsActive);
    const currentCount = filteredRows.filter(row => Boolean(row.BSIsActive)).length;
    const archivedCount = filteredRows.length - currentCount;
    const visibleRows = filteredRows.filter(row => Boolean(row.BSIsActive) === (blockSeasonView === 'current'));
    const deliveryAvailable = activeRows.filter(row => Boolean(row.BSAllowDeliveryNotes)).length;
    const sprayAvailable = activeRows.filter(row => Boolean(row.BSAllowSprayInstructions)).length;
    const usageCount = context.activeModule === 'market' ? deliveryAvailable : sprayAvailable;
    const usageLabel = context.activeModule === 'market' ? 'Available for delivery notes' : 'Available for spray instructions';

    const makeOptions = (key, label, values) => `<select data-block-filter="${key}"><option value="">All ${label}</option>${values.map(item => `<option value="${escapeHtml(item.value)}" ${blockSeasonFilters[key] === String(item.value) ? 'selected' : ''}>${escapeHtml(item.label)}</option>`).join('')}</select>`;
    const uniqueOptions = (idKey, nameKey) => [...new Map(rows.map(row => [
      String(row[idKey] ?? ''), { value: row[idKey], label: row[nameKey] || String(row[idKey] || '-') }
    ]).filter(([id]) => id !== '')).values()].sort((a, b) => String(a.label).localeCompare(String(b.label)));
    const years = [...new Set(rows.map(row => row.BSSeasonYear).filter(value => value != null))]
      .sort((a, b) => Number(b) - Number(a))
      .map(value => ({ value, label: value }));

    el.innerHTML = `
      <div class="block-season-summary-grid">
        <div class="block-season-summary-card"><span>Current</span><strong data-total-current>${activeRows.length}</strong></div>
        <div class="block-season-summary-card"><span>Archived</span><strong data-total-archived>${archivedRows.length}</strong></div>
        <div class="block-season-summary-card"><span>${usageLabel}</span><strong data-total-available>${usageCount}</strong></div>
      </div>
      <div class="block-season-tools">
        <div class="block-season-tabs" role="tablist" aria-label="BlockSeason status">
          <button type="button" class="block-season-tab ${blockSeasonView === 'current' ? 'active' : ''}" data-season-view="current">Current (<span data-filtered-current>${currentCount}</span>)</button>
          <button type="button" class="block-season-tab ${blockSeasonView === 'archived' ? 'active' : ''}" data-season-view="archived">Archived (<span data-filtered-archived>${archivedCount}</span>)</button>
        </div>
        <div class="block-season-filters">
          <input type="search" data-block-filter="search" value="${escapeHtml(blockSeasonFilters.search)}" placeholder="Search block seasons">
          ${makeOptions('project', 'projects', uniqueOptions('BSProjectId', 'ProjectName'))}
          ${makeOptions('farm', 'farms', uniqueOptions('BSFarmId', 'BSFarmName'))}
          ${makeOptions('crop', 'crops', uniqueOptions('BSCropId', 'CropDescription'))}
          ${makeOptions('year', 'years', years)}
        </div>
      </div>
      ${visibleRows.length ? `<div class="block-season-grid">${visibleRows.map(blockSeasonCardMarkup).join('')}</div>` : emptyBlockSeasonMarkup(rows.length)}`;
    bindBlockSeasonEvents(el);
  }

  function blockSeasonMatchesFilters(row) {
    const searchText = [
      row.ProjectName, row.ProjectCode, row.BSFarmName, row.BSFieldDescription,
      row.CropCode, row.CropDescription, row.VarietyCode, row.BSBlockNo,
      row.BSSeasonYear, row.BSWhseName
    ].join(' ').toLowerCase();
    return (!blockSeasonFilters.search || searchText.includes(blockSeasonFilters.search.toLowerCase()))
      && (!blockSeasonFilters.project || String(row.BSProjectId) === blockSeasonFilters.project)
      && (!blockSeasonFilters.farm || String(row.BSFarmId) === blockSeasonFilters.farm)
      && (!blockSeasonFilters.crop || String(row.BSCropId) === blockSeasonFilters.crop)
      && (!blockSeasonFilters.year || String(row.BSSeasonYear) === blockSeasonFilters.year);
  }

  function blockSeasonCardMarkup(row) {
    const farmColour = safeColour(row.BSFarmColour, '#2e7d32');
    const cropColour = safeColour(row.CropThemeColor, '#4d7c0f');
    const active = Boolean(row.BSIsActive);
    const projectInactive = row.BSProjectActive !== undefined
      && !(row.BSProjectActive === true || Number(row.BSProjectActive) === 1);
    const projectStatus = projectInactive
      ? `<i class="fas fa-ban block-season-project-status ${active ? 'warning' : 'muted'}" role="img" aria-label="${active ? 'Warning: Evolution project is inactive while this BlockSeason is active' : 'Evolution project is inactive'}" title="${active ? 'Evolution project is inactive while this BlockSeason is active' : 'Evolution project is inactive'}"></i>`
      : '';
    const sprayAvailable = active && Boolean(row.BSAllowSprayInstructions);
    const deliveryAvailable = active && Boolean(row.BSAllowDeliveryNotes);
    const sprayText = !active ? 'Spray instructions inactive' : sprayAvailable ? 'Spray instructions allowed' : 'Spray instructions not allowed';
    const deliveryText = !active ? 'Delivery notes inactive' : deliveryAvailable ? 'Delivery notes allowed' : 'Delivery notes not allowed';
    return `
      <article class="block-season-card" data-block-season-id="${escapeHtml(row.IdBlockSeason)}" style="--farm-colour:${farmColour};--crop-colour:${cropColour}">
        <div class="block-season-card-head">
          <div>
            <h3>${escapeHtml(row.BSSeasonYear || '-')}/${escapeHtml((Number(row.BSSeasonYear) || 0) + 1)} · Block ${escapeHtml(row.BSBlockNo || '-')}</h3>
            <div class="block-season-summary"><span class="block-season-farm">${escapeHtml(row.BSFarmName || 'No farm')}</span> · ${escapeHtml(row.BSFieldDescription || 'No field')} · ${escapeHtml(row.CropCode || row.CropDescription || 'No crop')} · ${escapeHtml(row.VarietyCode || 'No variety')}</div>
          </div>
          <span class="block-season-state ${active ? '' : 'inactive'}">${active ? 'Active' : 'Archived'}</span>
        </div>
        <div class="block-season-meta">
          <div><span>Project</span><strong>${escapeHtml(row.ProjectName || row.ProjectCode || '-')}${projectStatus}</strong></div>
          <div><span>Hectares</span><strong>${escapeHtml(row.BSHa ?? '-')} ha</strong></div>
          <div><span>Warehouse</span><strong>${escapeHtml(row.BSWhseName || '-')}</strong></div>
          <div><span>Planting date</span><strong>${escapeHtml(row.BSPlantDate ? String(row.BSPlantDate).slice(0,10) : '-')}</strong></div>
          <div><span>Harvest date</span><strong>${escapeHtml(row.BSHarvestDate ? String(row.BSHarvestDate).slice(0,10) : '-')}</strong></div>
          <div><span>Field allocation</span><strong>${escapeHtml(row.BSFieldDescription || '-')}</strong></div>
        </div>
        <div class="block-season-permissions">
          <span class="block-season-permission ${sprayAvailable ? '' : 'unavailable'}"><i class="fas ${sprayAvailable ? 'fa-check' : 'fa-minus'}" aria-hidden="true"></i>${escapeHtml(sprayText)}</span>
          <span class="block-season-permission ${deliveryAvailable ? '' : 'unavailable'}"><i class="fas ${deliveryAvailable ? 'fa-check' : 'fa-minus'}" aria-hidden="true"></i>${escapeHtml(deliveryText)}</span>
        </div>
        ${context.canEditAgri ? `<div class="block-season-card-actions"><button type="button" class="maintenance-btn" data-edit-block-season><i class="fas fa-edit"></i> Edit</button>${row.BSHasOperationalRecords ? '<span class="block-season-lock-note">In use · populated values locked</span>' : '<button type="button" class="maintenance-btn danger" data-delete-block-season>Delete</button>'}</div>` : ''}
      </article>`;
  }

  function emptyBlockSeasonMarkup(hasRows) {
    const viewLabel = blockSeasonView === 'current' ? 'current' : 'archived';
    return `<div class="maintenance-empty" data-block-season-empty>${hasRows ? `No ${viewLabel} Block Seasons match these filters.` : 'No Block Seasons found.'}</div>`;
  }

  function bindBlockSeasonEvents(el) {
    if (el.dataset.eventsBound) return;
    el.dataset.eventsBound = 'true';
    el.addEventListener('click', event => {
      const viewButton = event.target.closest('[data-season-view]');
      if (viewButton) {
        blockSeasonView = viewButton.dataset.seasonView;
        renderBlockSeasons();
        return;
      }
      const editButton = event.target.closest('[data-edit-block-season]');
      if (editButton) {
        const card = editButton.closest('[data-block-season-id]');
        const season = blockSeasonRows.find(row => String(row.IdBlockSeason) === card.dataset.blockSeasonId);
        openBlockSeasonModal(season, blockSeasonOptions);
        return;
      }
      const deleteButton = event.target.closest('[data-delete-block-season]');
      if (deleteButton) {
        const card = deleteButton.closest('[data-block-season-id]');
        const season = blockSeasonRows.find(row => String(row.IdBlockSeason) === card.dataset.blockSeasonId);
        if (season && !season.BSHasOperationalRecords) deleteBlockSeason(season, deleteButton);
      }
    });
    const updateFilter = input => {
      blockSeasonFilters[input.dataset.blockFilter] = input.value;
      const start = input.selectionStart;
      renderBlockSeasons();
      const replacement = el.querySelector(`[data-block-filter="${input.dataset.blockFilter}"]`);
      replacement?.focus();
      if (replacement && start != null && input.dataset.blockFilter === 'search') {
        replacement.setSelectionRange(start, start);
      }
    };
    el.addEventListener('input', event => {
      const input = event.target.closest('[data-block-filter="search"]');
      if (input) updateFilter(input);
    });
    el.addEventListener('change', event => {
      const input = event.target.closest('[data-block-filter]:not([data-block-filter="search"])');
      if (input) updateFilter(input);
    });
  }

  function updateBlockSeasonCounts() {
    const el = document.getElementById('block-seasons-content');
    const filtered = blockSeasonRows.filter(blockSeasonMatchesFilters);
    const currentCount = filtered.filter(row => Boolean(row.BSIsActive)).length;
    const archivedCount = filtered.length - currentCount;
    const activeRows = blockSeasonRows.filter(row => Boolean(row.BSIsActive));
    const usageCount = activeRows.filter(row => context.activeModule === 'market'
      ? Boolean(row.BSAllowDeliveryNotes)
      : Boolean(row.BSAllowSprayInstructions)).length;
    const setCount = (selector, value) => {
      const element = el.querySelector(selector);
      if (element) element.textContent = String(value);
    };
    setCount('[data-total-current]', activeRows.length);
    setCount('[data-total-archived]', blockSeasonRows.length - activeRows.length);
    setCount('[data-total-available]', usageCount);
    setCount('[data-filtered-current]', currentCount);
    setCount('[data-filtered-archived]', archivedCount);
  }

  function updateBlockSeasonCard(season) {
    const el = document.getElementById('block-seasons-content');
    const existing = [...el.querySelectorAll('[data-block-season-id]')]
      .find(card => card.dataset.blockSeasonId === String(season.IdBlockSeason));
    const shouldBeVisible = Boolean(season.BSIsActive) === (blockSeasonView === 'current')
      && blockSeasonMatchesFilters(season);
    if (existing && shouldBeVisible) {
      existing.outerHTML = blockSeasonCardMarkup(season);
    } else if (existing) {
      existing.remove();
    } else if (shouldBeVisible) {
      const empty = el.querySelector('[data-block-season-empty]');
      empty?.remove();
      let grid = el.querySelector('.block-season-grid');
      if (!grid) {
        grid = document.createElement('div');
        grid.className = 'block-season-grid';
        el.appendChild(grid);
      }
      grid.insertAdjacentHTML('afterbegin', blockSeasonCardMarkup(season));
    }

    const grid = el.querySelector('.block-season-grid');
    if (grid && !grid.children.length) {
      grid.remove();
    }
    if (!el.querySelector('.block-season-grid')) {
      const tools = el.querySelector('.block-season-tools');
      const empty = el.querySelector('[data-block-season-empty]');
      const emptyMarkup = emptyBlockSeasonMarkup(blockSeasonRows.length > 0);
      if (empty) {
        empty.outerHTML = emptyMarkup;
      } else if (tools) {
        tools.insertAdjacentHTML('afterend', emptyMarkup);
      }
    } else {
      el.querySelector('[data-block-season-empty]')?.remove();
    }
    updateBlockSeasonCounts();
  }

  async function deleteBlockSeason(season, button) {
    const confirmation = await Swal.fire({
      title:'Delete Block Season?',
      text:'This action cannot be undone.',
      icon:'warning',
      showCancelButton:true,
      confirmButtonText:'Delete',
      confirmButtonColor:'#b42318'
    });
    if (!confirmation.isConfirmed) return;
    const originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = 'Deleting…';
    try {
      await jsonFetch(`${apiBase}/block-seasons/${season.IdBlockSeason}`, {method:'DELETE'});
      blockSeasonRows = blockSeasonRows.filter(row => String(row.IdBlockSeason) !== String(season.IdBlockSeason));
      const el = document.getElementById('block-seasons-content');
      const card = [...el.querySelectorAll('[data-block-season-id]')]
        .find(item => item.dataset.blockSeasonId === String(season.IdBlockSeason));
      card?.remove();
      const grid = el.querySelector('.block-season-grid');
      if (grid && !grid.children.length) grid.remove();
      if (!el.querySelector('.block-season-grid')) {
        const tools = el.querySelector('.block-season-tools');
        const empty = el.querySelector('[data-block-season-empty]');
        const emptyMarkup = emptyBlockSeasonMarkup(blockSeasonRows.length > 0);
        if (empty) empty.outerHTML = emptyMarkup;
        else if (tools) tools.insertAdjacentHTML('afterend', emptyMarkup);
      }
      updateBlockSeasonCounts();
      Swal.fire({toast:true,position:'top-end',icon:'success',title:'Block Season deleted',showConfirmButton:false,timer:1600});
    } catch (error) {
      button.disabled = false;
      button.textContent = originalLabel;
      Swal.fire('Unable to delete', error.message, 'error');
    }
  }

  function upsertBlockSeason(season) {
    if (!season || season.IdBlockSeason == null) {
      throw new Error('The saved BlockSeason was not returned by the server.');
    }
    const index = blockSeasonRows.findIndex(row => String(row.IdBlockSeason) === String(season.IdBlockSeason));
    if (index >= 0) blockSeasonRows[index] = season;
    else blockSeasonRows.unshift(season);
    updateBlockSeasonCard(season);
  }

  async function loadFarms() {
    const el = document.getElementById('farms-content');
    el.innerHTML = '<div class="maintenance-loading">Loading farms...</div>';
    try {
      const rows = await jsonFetch(`${apiBase}/farms`);
      farmRows = rows;
      el.innerHTML = `
        ${context.canEditAgri ? `
          <form id="farm-create-form" class="people-create-form">
            <input name="farm_name" class="maintenance-inline-input people-table-name" placeholder="Farm name" required>
            <input name="farm_colour" type="color" value="#2E7D32" aria-label="Farm colour">
            <button type="submit" class="maintenance-btn primary">Add Farm</button>
          </form>` : ''}
        ${table(['ID','Name','Colour','Actions'], rows.map(farmRowMarkup))}`;
      const form = document.getElementById('farm-create-form');
      if (form) form.addEventListener('submit', async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const data = new FormData(form);
        const submit = form.querySelector('[type="submit"]');
        if (submit.disabled) return;
        const name = String(data.get('farm_name') || '').trim();
        const colour = String(data.get('farm_colour') || '');
        const originalLabel = submit.textContent;
        submit.disabled = true;
        submit.textContent = 'Adding…';
        try {
          const result = await jsonFetch(`${apiBase}/farms`, {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({name,colour})
          });
          if (result.id == null) throw new Error('The saved farm ID was not returned by the server.');
          const farm = { IdFarm: result.id, FarmName: name, FarmColour: colour };
          farmRows.push(farm);
          el.querySelector('tbody')?.insertAdjacentHTML('beforeend', farmRowMarkup(farm));
          addFarmToDependentOptions(farm);
          form.reset();
          Swal.fire({toast:true,position:'top-end',icon:'success',title:'Farm created',showConfirmButton:false,timer:1600});
        } catch (error) { Swal.fire('Unable to add', error.message, 'error'); }
        finally {
          submit.disabled = false;
          submit.textContent = originalLabel;
        }
      });
      if (context.canEditAgri) bindInlineRowEditing(el, 'farms', row =>
        (async () => {
          const name = row.querySelector('[data-farm-name]').value;
          const colour = row.querySelector('[data-farm-colour]').value;
          await jsonFetch(`${apiBase}/farms/${row.dataset.farmId}`, {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({name, colour})
          });
          const farmId = Number(row.dataset.farmId);
          const farm = farmRows.find(item => Number(item.IdFarm) === farmId);
          if (farm) {
            farm.FarmName = name;
            farm.FarmColour = colour;
            addFarmToDependentOptions(farm);
          }
          blockSeasonRows.filter(season => String(season.BSFarmId) === String(farmId)).forEach(season => {
            season.BSFarmName = name;
            season.BSFarmColour = colour;
            updateBlockSeasonCard(season);
          });
        })()
      );
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  async function loadPackhouses() {
    const el = document.getElementById('packhouses-content');
    try {
      const rows = await jsonFetch('/maintenance/api/market/packhouses');
      el.innerHTML = table(['Code','Name'], rows.map(r => `<tr><td>${escapeHtml(r.Code)}</td><td>${escapeHtml(r.Name)}</td></tr>`));
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  async function loadAgents() {
    const el = document.getElementById('agents-content');
    try {
      const rows = await jsonFetch('/maintenance/api/market/agents');
      el.innerHTML = table(['Account','Name','Group','Market commission','Agent commission','Discount','Actions'], rows.map(r => `
        <tr data-agent-id="${r.DCLink}">
          <td>${escapeHtml(r.Account)}</td><td>${escapeHtml(r.Name)}</td><td>${escapeHtml(r.Group || '')}</td>
          <td><span class="row-view-value" data-row-display="market_comm">${escapeHtml(r.MarketComm ?? 0)}</span><input class="maintenance-inline-input row-edit-field" data-row-field="market_comm" data-market-comm type="number" min="0" step="any" value="${escapeHtml(r.MarketComm ?? 0)}" required></td>
          <td><span class="row-view-value" data-row-display="agent_comm">${escapeHtml(r.AgentComm ?? 0)}</span><input class="maintenance-inline-input row-edit-field" data-row-field="agent_comm" data-agent-comm type="number" min="0" step="any" value="${escapeHtml(r.AgentComm ?? 0)}" required></td>
          <td><span class="row-view-value" data-row-display="discount">${escapeHtml(r.DiscountPercent ?? 0)}</span><input class="maintenance-inline-input row-edit-field" data-row-field="discount" data-discount type="number" min="0" step="any" value="${escapeHtml(r.DiscountPercent ?? 0)}" required></td>
          <td><button class="maintenance-btn" data-row-edit>Edit</button><span class="maintenance-actions row-edit-buttons"><button class="maintenance-btn primary" data-row-save>Save</button><button class="maintenance-btn" data-row-cancel>Cancel</button></span></td>
        </tr>`));
      bindInlineRowEditing(el, 'agents', row =>
        jsonFetch(`/maintenance/api/market/agents/${row.dataset.agentId}`, {
          method:'POST',
          headers:{'Content-Type':'application/json'},
          body:JSON.stringify({
            MarketComm:row.querySelector('[data-market-comm]').value,
            AgentComm:row.querySelector('[data-agent-comm]').value,
            DiscountPercent:row.querySelector('[data-discount]').value
          })
        })
      );
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  async function loadTransporters() {
    const el = document.getElementById('transporters-content');
    try {
      const rows = await jsonFetch('/maintenance/api/market/transporters');
      el.innerHTML = table(['Account','Name','Group'], rows.map(r => `<tr><td>${escapeHtml(r.Code)}</td><td>${escapeHtml(r.Name)}</td><td>${escapeHtml(r.Group || '')}</td></tr>`));
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  function sprayMethodRowMarkup(method, farms) {
    const availableFarms = farmRows.length ? farmRows : farms;
    const farmName = (availableFarms.find(farm => String(farm.IdFarm) === String(method.SprayMethodFarmId)) || {}).FarmName || '-';
    const farmOptions = availableFarms.map(farm => `<option value="${farm.IdFarm}" ${String(farm.IdFarm) === String(method.SprayMethodFarmId) ? 'selected' : ''}>${escapeHtml(farm.FarmName)}</option>`).join('');
    return `
      <tr data-method-id="${escapeHtml(method.IdSprayMethod)}">
        <td><span class="row-view-value" data-row-display="farm_name">${escapeHtml(farmName)}</span>${context.canEditAgri ? `<select data-row-field="farm_name" data-method-farm class="maintenance-inline-input row-edit-field" style="width:150px">${farmOptions}</select>` : ''}</td>
        <td><span class="row-view-value" data-row-display="method_name">${escapeHtml(method.SprayMethodName)}</span>${context.canEditAgri ? `<input data-row-field="method_name" data-method-name class="maintenance-inline-input row-edit-field" value="${escapeHtml(method.SprayMethodName)}" required>` : ''}</td>
        <td><span class="row-view-value" data-row-display="water">${escapeHtml(method.SprayMethodWaterPerHa ?? '')}</span>${context.canEditAgri ? `<input data-row-field="water" data-method-water class="maintenance-inline-input row-edit-field" type="number" min="0.01" step="any" value="${escapeHtml(method.SprayMethodWaterPerHa)}" required>` : ''}</td>
        <td><span class="row-view-value" data-row-display="tank">${escapeHtml(method.SprayMethodTankSize ?? '')}</span>${context.canEditAgri ? `<input data-row-field="tank" data-method-tank class="maintenance-inline-input row-edit-field" type="number" min="0.01" step="any" value="${escapeHtml(method.SprayMethodTankSize)}" required>` : ''}</td>
        <td>${context.canEditAgri ? '<button class="maintenance-btn" data-row-edit>Edit</button><span class="maintenance-actions row-edit-buttons"><button class="maintenance-btn primary" data-row-save>Save</button><button class="maintenance-btn" data-row-cancel>Cancel</button></span>' : ''}</td>
      </tr>`;
  }

  async function loadSprayMethods() {
    const el = document.getElementById('spray-methods-content');
    try {
      const [farms, rows] = await Promise.all([jsonFetch(`${apiBase}/farms`), jsonFetch('/maintenance/api/agri/spray-methods')]);
      farmRows = farms;
      const options = farms.map(f => `<option value="${f.IdFarm}">${escapeHtml(f.FarmName)}</option>`).join('');
      el.innerHTML = `
        ${context.canEditAgri ? `<form id="spray-method-form" class="maintenance-actions" style="padding:.75rem"><select name="farm_id" class="maintenance-inline-input" style="width:150px" required>${options}</select><input name="name" class="maintenance-inline-input" placeholder="Name" required><input name="water_per_ha" class="maintenance-inline-input" type="number" min="0.01" step="any" placeholder="Water/ha" required><input name="tank_size" class="maintenance-inline-input" type="number" min="0.01" step="any" placeholder="Tank size" required><button class="maintenance-btn primary" type="submit">Add</button></form>` : ''}
        ${table(['Farm','Name','Water/ha','Tank size','Actions'], rows.map(row => sprayMethodRowMarkup(row, farms)))}`;
      const form = document.getElementById('spray-method-form');
      if (form) form.addEventListener('submit', async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const submit = form.querySelector('[type="submit"]');
        if (submit.disabled) return;
        const data = new FormData(form);
        const farmId = Number(data.get('farm_id'));
        const name = String(data.get('name') || '').trim();
        const water = data.get('water_per_ha');
        const tank = data.get('tank_size');
        const originalLabel = submit.textContent;
        submit.disabled = true;
        submit.textContent = 'Adding…';
        try {
          const result = await jsonFetch('/maintenance/api/agri/spray-methods', {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({farm_id:farmId,name,water_per_ha:water,tank_size:tank})
          });
          if (result.id == null) throw new Error('The saved spray method ID was not returned by the server.');
          const method = {
            IdSprayMethod: result.id,
            SprayMethodFarmId: farmId,
            SprayMethodName: name,
            SprayMethodWaterPerHa: water,
            SprayMethodTankSize: tank
          };
          el.querySelector('tbody')?.insertAdjacentHTML('beforeend', sprayMethodRowMarkup(method, farms));
          form.reset();
        } catch (error) { Swal.fire('Unable to add', error.message, 'error'); }
        finally {
          submit.disabled = false;
          submit.textContent = originalLabel;
        }
      });
      if (context.canEditAgri) bindInlineRowEditing(el, 'spray-methods', row =>
        jsonFetch(`/maintenance/api/agri/spray-methods/${row.dataset.methodId}`, {
          method:'POST',
          headers:{'Content-Type':'application/json'},
          body:JSON.stringify({
            farm_id:row.querySelector('[data-method-farm]').value,
            name:row.querySelector('[data-method-name]').value,
            water_per_ha:row.querySelector('[data-method-water]').value,
            tank_size:row.querySelector('[data-method-tank]').value
          })
        })
      );
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  async function loadPeople() {
    const el = document.getElementById('people-content');
    el.innerHTML = '<div class="maintenance-loading">Loading people...</div>';
    try {
      const [farms, people] = await Promise.all([
        jsonFetch(`${apiBase}/farms`),
        jsonFetch('/maintenance/api/agri/people')
      ]);
      farmRows = farms;
      const currentFarms = () => farmRows.length ? farmRows : farms;
      const farmOptions = (selected = [], editableRow = false) => currentFarms().map(farm => `
        <label>
          <input type="checkbox" value="${farm.IdFarm}" ${editableRow ? 'data-row-field="farm_ids"' : ''} ${selected.some(id => String(id) === String(farm.IdFarm)) ? 'checked' : ''}>
          ${escapeHtml(farm.FarmName)}
        </label>`).join('');
      const farmNames = ids => currentFarms()
        .filter(farm => ids.some(id => String(id) === String(farm.IdFarm)))
        .map(farm => farm.FarmName)
        .join(', ') || '—';
      const personRowMarkup = person => `
        <tr data-person-id="${escapeHtml(person.id)}">
          <td>${escapeHtml(person.id)}</td>
          <td><span class="row-view-value" data-row-display="person_name">${escapeHtml(person.name)}</span>${context.canEditAgri ? `<input class="maintenance-inline-input people-table-name row-edit-field" data-row-field="person_name" data-person-name value="${escapeHtml(person.name)}" required>` : ''}</td>
          <td><span class="row-view-value" data-row-display="farm_ids">${escapeHtml(farmNames(person.farm_ids || []))}</span>${context.canEditAgri ? `<div class="people-farm-list row-edit-field">${farmOptions(person.farm_ids || [], true)}</div>` : ''}</td>
          <td><span class="row-view-value" data-row-display="responsible">${person.is_responsible ? 'Yes' : 'No'}</span>${context.canEditAgri ? `<label class="maintenance-toggle row-edit-field"><input type="checkbox" data-row-field="responsible" data-person-responsible ${person.is_responsible ? 'checked' : ''}> Spray responsible</label>` : ''}</td>
          <td>${context.canEditAgri ? '<button class="maintenance-btn" data-row-edit>Edit</button><span class="maintenance-actions row-edit-buttons"><button class="maintenance-btn primary" data-row-save>Save</button><button class="maintenance-btn" data-row-cancel>Cancel</button></span>' : ''}</td>
        </tr>`;

      el.innerHTML = `
        ${context.canEditAgri ? `
          <form id="person-form" class="people-create-form">
            <input name="person_name" class="maintenance-inline-input people-table-name" placeholder="Person name" required>
            <label class="maintenance-toggle"><input type="checkbox" name="person_responsible"> Spray execution responsible</label>
            <div class="people-farm-list">${farmOptions()}</div>
            <button type="submit" class="maintenance-btn primary">Add Person</button>
          </form>` : ''}
        ${table(['ID','Name','Assigned farms','Spray responsible','Actions'], people.map(personRowMarkup))}`;

      const form = document.getElementById('person-form');
      if (form) form.addEventListener('submit', async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        const submit = form.querySelector('[type="submit"]');
        if (submit.disabled) return;
        const name = form.querySelector('[name="person_name"]').value.trim();
        const farmIds = [...form.querySelectorAll('.people-farm-list input:checked')].map(input => Number(input.value));
        const isResponsible = form.querySelector('[name="person_responsible"]').checked;
        const originalLabel = submit.textContent;
        submit.disabled = true;
        submit.textContent = 'Adding…';
        try {
          const result = await jsonFetch('/maintenance/api/agri/people', {
            method: 'POST',
            headers: {'Content-Type':'application/json'},
            body: JSON.stringify({
              name,
              is_responsible: isResponsible,
              farm_ids: farmIds
            })
          });
          if (result.id == null) throw new Error('The saved person ID was not returned by the server.');
          el.querySelector('tbody')?.insertAdjacentHTML('beforeend', personRowMarkup({
            id:result.id, name, is_responsible:isResponsible, farm_ids:farmIds
          }));
          form.reset();
        } catch (error) { Swal.fire('Unable to add', error.message, 'error'); }
        finally {
          submit.disabled = false;
          submit.textContent = originalLabel;
        }
      });

      if (context.canEditAgri) bindInlineRowEditing(el, 'people', row => {
        const farmIds = [...row.querySelectorAll('.people-farm-list input:checked')].map(input => Number(input.value));
        return jsonFetch(`/maintenance/api/agri/people/${row.dataset.personId}`, {
          method: 'POST',
          headers: {'Content-Type':'application/json'},
          body: JSON.stringify({
            name: row.querySelector('[data-person-name]').value,
            is_responsible: row.querySelector('[data-person-responsible]').checked,
            farm_ids: farmIds
          })
        });
      });
    } catch (error) { el.innerHTML = `<div class="maintenance-empty">${escapeHtml(error.message)}</div>`; }
  }

  document.querySelectorAll('.maintenance-nav-item').forEach(button => button.addEventListener('click', () => {
    document.querySelectorAll('.maintenance-nav-item').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.maintenance-section').forEach(s => s.classList.remove('active'));
    button.classList.add('active');
    document.getElementById(`section-${button.dataset.section}`).classList.add('active');
    const key = button.dataset.section;
    uiState.activeSection = key;
    if (!loaded.has(key)) {
      loaded.add(key);
      ({'block-seasons':loadBlockSeasons,'farms':loadFarms,'packhouses':loadPackhouses,'agents':loadAgents,'transporters':loadTransporters,'spray-methods':loadSprayMethods,'people':loadPeople}[key]?.());
    }
  }));

  loadBlockSeasons();
  loaded.add('block-seasons');
})();
