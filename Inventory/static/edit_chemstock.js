document.addEventListener('DOMContentLoaded', () => {
  const editBtn = document.getElementById('edit-chemstock-btn');
  const modal = document.getElementById('edit-chemstock-modal');
  if (!editBtn || !modal) return;

  const cancelBtn = document.getElementById('cancel-edit-chemstock');
  const closeBtn = document.getElementById('close-edit-chemstock');
  const saveBtn = document.getElementById('save-edit-chemstock');
  const addCropBtn = document.getElementById('add-crop-row');
  const cropRows = document.getElementById('crop-rows');
  const ingredientSearch = document.getElementById('edit-active-search');
  const ingredientChips = document.getElementById('edit-active-chips');
  const ingredientOptions = document.getElementById('edit-active-options');
  const inputColour = document.getElementById('edit-colour');
  const inputRegistration = document.getElementById('edit-registration');
  const message = document.getElementById('chemstock-message');
  const loading = document.getElementById('chemstock-loading');
  const formContent = document.getElementById('chemstock-form-content');

  let options = null;
  let selectedIngredients = new Map();
  let dirty = false;
  let saving = false;
  let chemstock = CHEMSTOCK;

  function showMessage(text) {
    message.textContent = text || '';
    message.classList.toggle('visible', Boolean(text));
  }

  function markDirty() {
    dirty = true;
  }

  function ingredientName(item) {
    return item.ChemActIngredient || item.name || '';
  }

  function ingredientId(item) {
    return item.IdChemAct || item.id;
  }

  function renderIngredientPicker() {
    ingredientChips.replaceChildren();
    selectedIngredients.forEach((name, id) => {
      const chip = document.createElement('span');
      chip.className = 'ingredient-chip';
      const label = document.createElement('span');
      label.textContent = name;
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'ingredient-chip-remove';
      remove.setAttribute('aria-label', `Remove ${name}`);
      remove.title = `Remove ${name}`;
      const icon = document.createElement('i');
      icon.className = 'fas fa-times';
      icon.setAttribute('aria-hidden', 'true');
      remove.appendChild(icon);
      remove.addEventListener('click', () => {
        selectedIngredients.delete(id);
        renderIngredientPicker();
        markDirty();
      });
      chip.append(label, remove);
      ingredientChips.appendChild(chip);
    });

    const query = ingredientSearch.value.trim().toLocaleLowerCase();
    const matches = (options?.active_ingredients || []).filter(item => {
      const id = String(ingredientId(item));
      return !selectedIngredients.has(id) && ingredientName(item).toLocaleLowerCase().includes(query);
    });
    ingredientOptions.replaceChildren();
    if (!matches.length) {
      const empty = document.createElement('div');
      empty.className = 'ingredient-empty';
      empty.textContent = options?.active_ingredients?.length
        ? 'No matching active ingredients.'
        : 'No active ingredients are available.';
      ingredientOptions.appendChild(empty);
    } else {
      matches.forEach(item => {
        const id = String(ingredientId(item));
        const name = ingredientName(item);
        const option = document.createElement('button');
        option.type = 'button';
        option.className = 'ingredient-option';
        option.setAttribute('role', 'option');
        option.textContent = name;
        option.addEventListener('click', () => {
          if (!selectedIngredients.has(id)) selectedIngredients.set(id, name);
          ingredientSearch.value = '';
          ingredientOptions.hidden = true;
          renderIngredientPicker();
          markDirty();
        });
        ingredientOptions.appendChild(option);
      });
    }
  }

  function cropOptionId(item) {
    return item.IdCrop || item.id;
  }

  function cropOptionDescription(item) {
    return item.CropDescription || item.description || item.CropCode || '';
  }

  function typeOptionValue(item) {
    return typeof item === 'string' ? item : (item.StkCrpType || item.type || '');
  }

  function addSelectOptions(select, items, valueFor, textFor) {
    items.forEach(item => {
      const value = valueFor(item);
      if (value === null || value === undefined || value === '') return;
      const option = document.createElement('option');
      option.value = value;
      option.textContent = textFor(item);
      select.appendChild(option);
    });
  }

  function createInlineEditor(placeholder, actionText, onAdd) {
    const editor = document.createElement('div');
    editor.className = 'inline-editor';
    editor.hidden = true;
    const input = document.createElement('input');
    input.type = 'text';
    input.placeholder = placeholder;
    input.setAttribute('aria-label', placeholder);
    const action = document.createElement('button');
    action.type = 'button';
    action.className = 'btn-primary chemstock-inline-submit';
    action.textContent = actionText;
    action.addEventListener('click', () => onAdd(input, action));
    editor.append(input, action);
    return editor;
  }

  async function createCrop(input, action, cropSelect, editor) {
    const description = input.value.trim();
    if (!description) {
      showMessage('Enter a crop description before choosing Add crop.');
      input.focus();
      return;
    }

    action.disabled = true;
    const originalText = action.textContent;
    action.textContent = 'Adding...';
    showMessage('');
    try {
      const response = await fetch('/market/maintenance/add-item', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          fieldType: 'product',
          newCode: '',
          newDescription: description
        })
      });
      const result = await response.json();
      if (!response.ok || !result.success || !result.crop) {
        throw new Error(result.error || result.message || 'Could not create the crop.');
      }

      const crop = result.crop;
      options.crops = options.crops || [];
      if (!options.crops.some(item => String(cropOptionId(item)) === String(crop.id))) {
        options.crops.push({
          IdCrop: crop.id,
          CropCode: crop.code,
          CropDescription: crop.description
        });
        const option = document.createElement('option');
        option.value = crop.id;
        option.textContent = crop.description;
        cropSelect.appendChild(option);
      }
      cropSelect.value = String(crop.id);
      input.value = '';
      editor.hidden = true;
      action.textContent = originalText;
      markDirty();
      if (!result.created) showMessage('That crop already exists and has been selected.');
    } catch (error) {
      showMessage(error.message || 'Could not create the crop.');
    } finally {
      action.disabled = false;
      action.textContent = originalText;
    }
  }

  function addType(input, action, typeSelect, editor) {
    const value = input.value.trim();
    if (!value) {
      showMessage('Enter a type before choosing Add type.');
      input.focus();
      return;
    }
    const existing = Array.from(typeSelect.options).find(
      option => option.value.toLocaleLowerCase() === value.toLocaleLowerCase()
    );
    if (!existing) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = value;
      typeSelect.appendChild(option);
    }
    typeSelect.value = existing ? existing.value : value;
    input.value = '';
    editor.hidden = true;
    showMessage('');
    markDirty();
  }

  function createCropCard(crop = {}) {
    const card = document.createElement('article');
    card.className = 'crop-row';

    const heading = document.createElement('div');
    heading.className = 'crop-row-header';
    const title = document.createElement('h5');
    title.className = 'crop-row-title';
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'chemstock-icon-button danger';
    remove.setAttribute('aria-label', 'Remove crop registration');
    remove.title = 'Remove crop registration';
    const removeIcon = document.createElement('i');
    removeIcon.className = 'fas fa-trash-alt';
    removeIcon.setAttribute('aria-hidden', 'true');
    remove.appendChild(removeIcon);
    remove.addEventListener('click', () => {
      card.remove();
      updateCropCardTitles();
      markDirty();
    });
    heading.append(title, remove);

    const fields = document.createElement('div');
    fields.className = 'crop-row-fields';

    const cropField = document.createElement('div');
    cropField.className = 'chemstock-field';
    const cropLabel = document.createElement('label');
    cropLabel.textContent = 'Crop';
    const cropActions = document.createElement('div');
    cropActions.className = 'crop-select-actions';
    const cropSelect = document.createElement('select');
    cropSelect.className = 'chemstock-control';
    cropSelect.appendChild(new Option('Select a crop', ''));
    addSelectOptions(cropSelect, options?.crops || [], cropOptionId, cropOptionDescription);
    const addCropToggle = document.createElement('button');
    addCropToggle.type = 'button';
    addCropToggle.className = 'chemstock-icon-button';
    addCropToggle.setAttribute('aria-label', 'Add new crop');
    addCropToggle.title = 'Add new crop';
    const addCropIcon = document.createElement('i');
    addCropIcon.className = 'fas fa-plus';
    addCropIcon.setAttribute('aria-hidden', 'true');
    addCropToggle.appendChild(addCropIcon);
    const cropEditor = createInlineEditor('Crop description', 'Add crop', (input, action) => {
      createCrop(input, action, cropSelect, cropEditor);
    });
    addCropToggle.addEventListener('click', () => {
      cropEditor.hidden = !cropEditor.hidden;
      if (!cropEditor.hidden) cropEditor.querySelector('input').focus();
    });
    cropActions.append(cropSelect, addCropToggle);
    cropLabel.htmlFor = `crop-${Math.random().toString(36).slice(2)}`;
    cropSelect.id = cropLabel.htmlFor;
    cropField.append(cropLabel, cropActions, cropEditor);

    const typeField = document.createElement('div');
    typeField.className = 'chemstock-field';
    const typeLabel = document.createElement('label');
    typeLabel.textContent = 'Type';
    const typeActions = document.createElement('div');
    typeActions.className = 'crop-select-actions';
    const typeSelect = document.createElement('select');
    typeSelect.className = 'chemstock-control';
    typeSelect.appendChild(new Option('Select a type', ''));
    addSelectOptions(typeSelect, options?.types || [], typeOptionValue, typeOptionValue);
    const addTypeToggle = document.createElement('button');
    addTypeToggle.type = 'button';
    addTypeToggle.className = 'chemstock-icon-button';
    addTypeToggle.setAttribute('aria-label', 'Add new type');
    addTypeToggle.title = 'Add new type';
    const addTypeIcon = document.createElement('i');
    addTypeIcon.className = 'fas fa-plus';
    addTypeIcon.setAttribute('aria-hidden', 'true');
    addTypeToggle.appendChild(addTypeIcon);
    const typeEditor = createInlineEditor('Type name', 'Add type', (input, action) => {
      addType(input, action, typeSelect, typeEditor);
    });
    addTypeToggle.addEventListener('click', () => {
      typeEditor.hidden = !typeEditor.hidden;
      if (!typeEditor.hidden) typeEditor.querySelector('input').focus();
    });
    typeActions.append(typeSelect, addTypeToggle);
    typeLabel.htmlFor = `type-${Math.random().toString(36).slice(2)}`;
    typeSelect.id = typeLabel.htmlFor;
    typeField.append(typeLabel, typeActions, typeEditor);

    const functionField = document.createElement('div');
    functionField.className = 'chemstock-field';
    const functionLabel = document.createElement('label');
    functionLabel.textContent = 'Function';
    const functionInput = document.createElement('input');
    functionInput.type = 'text';
    functionInput.className = 'chemstock-control';
    functionInput.placeholder = 'e.g. Herbicide';
    functionLabel.htmlFor = `function-${Math.random().toString(36).slice(2)}`;
    functionInput.id = functionLabel.htmlFor;
    functionField.append(functionLabel, functionInput);

    const withholdingField = document.createElement('div');
    withholdingField.className = 'chemstock-field';
    const withholdingLabel = document.createElement('label');
    withholdingLabel.textContent = 'Withholding Period';
    const withholdingInput = document.createElement('input');
    withholdingInput.type = 'text';
    withholdingInput.className = 'chemstock-control';
    withholdingInput.placeholder = 'e.g. 7 days';
    withholdingLabel.htmlFor = `withholding-${Math.random().toString(36).slice(2)}`;
    withholdingInput.id = withholdingLabel.htmlFor;
    withholdingField.append(withholdingLabel, withholdingInput);

    cropSelect.value = crop.CropId ? String(crop.CropId) : '';
    typeSelect.value = crop.Type || '';
    if (crop.Type && !Array.from(typeSelect.options).some(option => option.value === crop.Type)) {
      const savedType = new Option(crop.Type, crop.Type);
      typeSelect.appendChild(savedType);
      typeSelect.value = crop.Type;
    }
    functionInput.value = crop.Function || '';
    withholdingInput.value = crop.WithholdingPeriod === '-' ? '' : (crop.WithholdingPeriod || '');

    [cropSelect, typeSelect, functionInput, withholdingInput].forEach(control => {
      control.addEventListener('change', markDirty);
      control.addEventListener('input', markDirty);
    });
    fields.append(cropField, typeField, functionField, withholdingField);
    card.append(heading, fields);
    updateCropCardTitles();
    return card;
  }

  function updateCropCardTitles() {
    Array.from(cropRows.querySelectorAll('.crop-row-title')).forEach((title, index) => {
      title.textContent = `Registration ${index + 1}`;
    });
  }

  function populateOptions() {
    inputColour.replaceChildren(new Option('Select a colour code', ''));
    addSelectOptions(
      inputColour,
      options?.colour_codes || [],
      item => item.IdChemCol || item.id,
      item => item.ChemColCode || item.code || ''
    );
    inputColour.value = chemstock.ColourCodeId ? String(chemstock.ColourCodeId) : '';
    inputRegistration.value = chemstock.RegNumber || '';

    selectedIngredients = new Map();
    const selectedIds = new Set((chemstock.ActiveIngredientIds || []).map(String));
    (options?.active_ingredients || []).forEach(item => {
      const id = String(ingredientId(item));
      if (selectedIds.has(id)) selectedIngredients.set(id, ingredientName(item));
    });
    renderIngredientPicker();
    cropRows.replaceChildren();
    (chemstock.Crops || []).forEach(crop => cropRows.appendChild(createCropCard(crop)));
  }

  async function openModal() {
    modal.style.display = 'flex';
    dirty = false;
    let loaded = false;
    showMessage('');
    formContent.hidden = true;
    loading.hidden = false;
    saveBtn.disabled = true;
    try {
      const response = await fetch('/inventory/product/chemstock_options');
      const result = await response.json();
      if (!response.ok || !result.success) {
        throw new Error(result.message || 'Could not load ChemStock options.');
      }
      options = result;
      populateOptions();
      formContent.hidden = false;
      loaded = true;
    } catch (error) {
      showMessage(error.message || 'Could not load ChemStock options.');
    } finally {
      loading.hidden = true;
      saveBtn.disabled = !loaded;
    }
  }

  function closeModal() {
    if (saving) return;
    if (dirty && !window.confirm('Discard your unsaved ChemStock changes?')) return;
    modal.style.display = 'none';
    ingredientOptions.hidden = true;
    dirty = false;
  }

  function renderSavedChemstock(value) {
    document.getElementById('reg-active').textContent =
      value.ActiveIngredients?.join(' + ') || value.ActiveIngredient || '—';
    document.getElementById('reg-colour').textContent = value.ColourCode || '—';
    document.getElementById('reg-number').textContent = value.RegNumber || '—';
    const wrapper = document.getElementById('reg-crops-wrap');
    wrapper.replaceChildren();
    if (!value.Crops?.length) {
      const empty = document.createElement('div');
      empty.className = 'empty-state';
      empty.textContent = 'No crop registrations on file.';
      wrapper.appendChild(empty);
      return;
    }

    const container = document.createElement('div');
    container.className = 'table-container';
    const table = document.createElement('table');
    table.className = 'table-compact';
    const head = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['Crop', 'Type', 'Function', 'Withholding Period'].forEach(text => {
      const cell = document.createElement('th');
      cell.textContent = text;
      headerRow.appendChild(cell);
    });
    head.appendChild(headerRow);
    const body = document.createElement('tbody');
    value.Crops.forEach(crop => {
      const row = document.createElement('tr');
      [crop.CropDescription, crop.Type, crop.Function, crop.WithholdingPeriod].forEach(text => {
        const cell = document.createElement('td');
        cell.textContent = text || '—';
        row.appendChild(cell);
      });
      body.appendChild(row);
    });
    table.append(head, body);
    container.appendChild(table);
    wrapper.appendChild(container);
  }

  async function saveChemstock() {
    if (saving) return;
    showMessage('');
    const cards = Array.from(cropRows.querySelectorAll('.crop-row'));
    const crops = [];
    for (const card of cards) {
      const crop = card.querySelector('.crop-row-fields select:first-of-type');
      const selects = card.querySelectorAll('.crop-row-fields select');
      const inputs = card.querySelectorAll('.crop-row-fields input.chemstock-control');
      if (!crop.value) {
        showMessage('Choose a crop for every crop registration.');
        crop.focus();
        return;
      }
      crops.push({
        crop: crop.value,
        type: selects[1]?.value || '',
        function: inputs[0]?.value.trim() || '',
        withholding: inputs[1]?.value.trim() || ''
      });
    }

    const payload = {
      active_ingredient_ids: Array.from(selectedIngredients.keys()),
      colour_code: inputColour.value || null,
      registration_number: inputRegistration.value.trim() || null,
      crops
    };

    saving = true;
    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    modal.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(`/inventory/product/${PRODUCT_STOCK_LINK}/update-chemstock`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok || !result.success) {
        throw new Error(result.message || 'Failed to save ChemStock details.');
      }
      chemstock = result.chemstock;
      renderSavedChemstock(chemstock);
      dirty = false;
      modal.style.display = 'none';
    } catch (error) {
      showMessage(error.message || 'Failed to save ChemStock details.');
    } finally {
      saving = false;
      saveBtn.disabled = false;
      saveBtn.textContent = 'Save changes';
      modal.removeAttribute('aria-busy');
    }
  }

  editBtn.addEventListener('click', openModal);
  cancelBtn.addEventListener('click', closeModal);
  closeBtn.addEventListener('click', closeModal);
  addCropBtn.addEventListener('click', () => {
    cropRows.appendChild(createCropCard());
    markDirty();
  });
  saveBtn.addEventListener('click', saveChemstock);
  inputColour.addEventListener('change', markDirty);
  inputRegistration.addEventListener('input', markDirty);
  ingredientSearch.addEventListener('focus', () => {
    ingredientOptions.hidden = false;
    renderIngredientPicker();
  });
  ingredientSearch.addEventListener('input', () => {
    ingredientOptions.hidden = false;
    renderIngredientPicker();
  });
  ingredientSearch.addEventListener('keydown', event => {
    if (event.key === 'Escape') ingredientOptions.hidden = true;
    if (event.key === 'ArrowDown') ingredientOptions.querySelector('button')?.focus();
  });
  ingredientOptions.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      ingredientOptions.hidden = true;
      ingredientSearch.focus();
    }
  });
  document.addEventListener('click', event => {
    if (!event.target.closest('.ingredient-picker')) ingredientOptions.hidden = true;
  });
  modal.addEventListener('click', event => {
    if (event.target === modal) closeModal();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && modal.style.display === 'flex') closeModal();
  });
});
