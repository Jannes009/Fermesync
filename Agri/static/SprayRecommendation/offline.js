import { db } from '/main_static/offline/db.js?v=62';

const CACHE_MAX_AGE = 7 * 24 * 60 * 60 * 1000;
const DEVICE_SETTINGS_KEY = 'agri_device_settings';
const DEFAULT_DEVICE_SETTINGS = {
    catalog: { mode: 'auto', auto_policy: 'page_load', interval_ms: 86400000 },
    spray: { mode: 'auto', auto_policy: 'page_load', interval_ms: 86400000 },
    execution: { mode: 'auto', auto_policy: 'page_load', interval_ms: 86400000 }
};
const userId = String(window.CURRENT_USER_ID || 'unknown');
const readyResolver = window.resolveSprayOfflineReady;

function now() {
    return Date.now();
}

function isFresh(refreshedAt, maxAge = CACHE_MAX_AGE) {
    return Number.isFinite(Number(refreshedAt)) && now() - Number(refreshedAt) < maxAge;
}

function normalizeDeviceSettings(value) {
    const settings = value || {};
    return ['catalog', 'spray', 'execution'].reduce((result, section) => {
        const source = { ...DEFAULT_DEVICE_SETTINGS[section], ...(settings[section] || {}) };
        const interval = Number(source.interval_ms);
        result[section] = {
            mode: source.mode === 'manual' ? 'manual' : 'auto',
            auto_policy: source.auto_policy === 'interval' ? 'interval' : 'page_load',
            interval_ms: Number.isFinite(interval) && interval > 0 ? interval : DEFAULT_DEVICE_SETTINGS[section].interval_ms
        };
        return result;
    }, {});
}

async function readDeviceSettings() {
    const record = await db.meta.get(DEVICE_SETTINGS_KEY);
    const hasUserSettings = record?.user_saved === true;
    const settings = hasUserSettings
        ? normalizeDeviceSettings(record.value)
        : normalizeDeviceSettings(DEFAULT_DEVICE_SETTINGS);
    if (!hasUserSettings) {
        await db.meta.put({ key: DEVICE_SETTINGS_KEY, value: settings, user_saved: false, updated_at: now() });
    } else if (!record.value?.execution) {
        await db.meta.put({ ...record, value: settings, updated_at: now() });
    }
    return settings;
}

async function saveDeviceSettings(value) {
    const current = await readDeviceSettings();
    const settings = normalizeDeviceSettings({ ...current, ...value });
    await db.meta.put({ key: DEVICE_SETTINGS_KEY, value: settings, user_saved: true, updated_at: now() });
    return settings;
}

async function shouldRefresh(section, refreshedAt, pageLoad = false) {
    const settings = await readDeviceSettings();
    const policy = settings[section] || DEFAULT_DEVICE_SETTINGS[section];
    if (policy.mode !== 'auto') return false;
    if (!Number.isFinite(Number(refreshedAt))) return true;
    if (policy.auto_policy === 'page_load') return pageLoad;
    return !isFresh(refreshedAt, policy.interval_ms);
}

async function readProjects() {
    const record = await db.spray_projects.get(`user:${userId}`);
    return record || null;
}

async function fetchProjects(force = false) {
    const cached = await readProjects();
    const refreshDue = await shouldRefresh('catalog', cached?.refreshed_at, true);
    const cacheHasCurrentBlockSeasonData = (cached?.projects || []).length > 0 && cached.projects.every(project =>
        Object.prototype.hasOwnProperty.call(project, 'block_season_id') &&
        Object.prototype.hasOwnProperty.call(project, 'field_id') &&
        Object.prototype.hasOwnProperty.call(project, 'field_description')
    );
    if (!force && cached?.projects?.length && !refreshDue && cacheHasCurrentBlockSeasonData) {
        return { projects: cached.projects, refreshed_at: cached.refreshed_at, source: 'cache' };
    }
    if (!navigator.onLine) {
        return cacheHasCurrentBlockSeasonData
            ? { projects: cached.projects, refreshed_at: cached.refreshed_at, source: 'cache' }
            : { projects: [], refreshed_at: null, source: 'offline' };
    }

    let response;
    try {
        response = await fetch('/agri/fetch_projects_for_warehouse', { credentials: 'same-origin' });
    } catch (error) {
        if (cacheHasCurrentBlockSeasonData) {
            return { projects: cached.projects, refreshed_at: cached.refreshed_at, source: 'cache' };
        }
        throw error;
    }
    const data = await response.json();
    if (!response.ok || !data.success) {
        if (cacheHasCurrentBlockSeasonData) {
            return { projects: cached.projects, refreshed_at: cached.refreshed_at, source: 'cache' };
        }
        throw new Error(data.message || `Unable to fetch projects (${response.status})`);
    }
    const refreshedAt = now();
    await db.spray_projects.put({
        id: `user:${userId}`,
        projects: data.projects || [],
        refreshed_at: refreshedAt
    });
    return { projects: data.projects || [], refreshed_at: refreshedAt, source: 'network' };
}

async function readProducts() {
    const products = await db.spray_product_catalog.toArray();
    if (!products.length) return { products: [], refreshed_at: null };
    return {
        products,
        refreshed_at: Math.min(...products.map(product => Number(product.refreshed_at) || 0))
    };
}

async function refreshProducts(force = false) {
    const cached = await readProducts();
    const refreshDue = await shouldRefresh('catalog', cached.refreshed_at, true);
    if (!force && cached.products.length && !refreshDue) {
        return { ...cached, source: 'cache' };
    }
    if (!navigator.onLine) return { ...cached, source: 'cache' };
    let response;
    try {
        response = await fetch('/agri/fetch_products_for_catalog', { credentials: 'same-origin' });
    } catch (error) {
        return { ...cached, source: 'cache' };
    }
    const data = await response.json();
    if (!response.ok || !data.success) return { ...cached, source: 'cache' };
    const refreshedAt = now();
    await db.spray_product_catalog.clear();
    await db.spray_product_catalog.bulkPut((data.products || []).map(product => ({
        ...product,
        stock_id: Number(product.product_link),
        refreshed_at: refreshedAt
    })));
    return { ...(await readProducts()), source: 'network' };
}

async function readMethods() {
    return db.spray_method_catalog.toArray();
}

async function refreshMethods(force = false) {
    const cached = await readMethods();
    const refreshedAt = cached.length ? Math.min(...cached.map(item => Number(item.refreshed_at) || 0)) : null;
    const refreshDue = await shouldRefresh('catalog', refreshedAt, true);
    if (!force && cached.length && !refreshDue) return { methods: cached, refreshed_at: refreshedAt, source: 'cache' };
    if (!navigator.onLine) return { methods: cached, refreshed_at: refreshedAt, source: 'cache' };
    let response;
    try {
        response = await fetch('/agri/fetch_methods_for_farms', { credentials: 'same-origin' });
    } catch (error) {
        return { methods: cached, refreshed_at: refreshedAt, source: 'cache' };
    }
    const data = await response.json();
    if (!response.ok || !data.success) return { methods: cached, refreshed_at: refreshedAt, source: 'cache' };
    const records = new Map();
    (data.methods || []).forEach(method => {
        if (method.farm_id === null || method.farm_id === undefined ||
            String(method.farm_id).trim() === '') {
            throw new Error('Spray methods include a record without a farm ID.');
        }
        const farmId = Number(method.farm_id);
        if (!Number.isSafeInteger(farmId)) {
            throw new Error('Spray methods include an invalid farm ID.');
        }
        if (!records.has(farmId)) records.set(farmId, { farm_id: farmId, methods: [], refreshed_at: now() });
        records.get(farmId).methods.push(method);
    });
    await db.spray_method_catalog.clear();
    await db.spray_method_catalog.bulkPut(Array.from(records.values()));
    return { methods: await readMethods(), refreshed_at: now(), source: 'network' };
}

function productsForProjects(projects) {
    const selectedWarehouses = new Set((projects || []).map(project => String(project.warehouse_id)));
    const selectedCrops = new Set((projects || []).map(project => String(project.crop_id)));
    return readProducts().then(result => ({
        products: result.products.filter(product =>
            product.warehouse_ids?.some(id => selectedWarehouses.has(String(id))) &&
            product.crop_ids?.some(id => selectedCrops.has(String(id)))
        ),
        refreshed_at: result.refreshed_at,
        source: 'cache'
    }));
}

async function fetchMethods(farmId) {
    if (farmId === null || farmId === undefined || String(farmId).trim() === '') {
        throw new TypeError('A farm ID is required to fetch spray methods.');
    }
    const normalizedFarmId = Number(farmId);
    if (!Number.isSafeInteger(normalizedFarmId)) {
        throw new TypeError('A valid farm ID is required to fetch spray methods.');
    }
    const record = await db.spray_method_catalog.get(normalizedFarmId);
    return record || { methods: [], refreshed_at: null, source: 'cache' };
}

async function initializeData(force = false) {
    const projectsResult = await fetchProjects(force);
    const productsResult = await refreshProducts(force);
    const methodsResult = await refreshMethods(force);
    return { projects: projectsResult.projects, products: productsResult, methods: methodsResult };
}

function localRecommendationId() {
    const uuid = crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
    return `local-${uuid}`;
}

async function saveLocalRecommendation(payload, status, response = null, error = null) {
    const id = response?.id || localRecommendationId();
    const record = {
        user_id: userId,
        id,
        local_id: response?.id ? null : id,
        status,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        spray_no: response?.spray_no || `Pending ${id.slice(-8)}`,
        spray_date: payload.spray_date || null,
        spray_week: payload.spray_week || null,
        description: payload.spray_description || '',
        warehouse_id: payload.warehouse_id || null,
        block_season_ids: (payload.projects || []).map(project => project.block_season_id),
        detail: payload,
        error: error ? String(error) : null,
        backend: response || null
    };
    await db.spray_recommendations.put(record);
    return record;
}

async function postRecommendation(payload) {
    const response = await fetch('/agri/spray-recommendation/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok || !data.success) {
        const error = new Error(data.message || 'Failed to save recommendation');
        error.status = response.status;
        throw error;
    }

    let finalStatus = 'RECOMMENDED';
    if (payload.create_execution_immediately) {
        const executionResponse = await fetch('/agri/execution/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ recommendation_ids: [data.id], execution_date: payload.spray_date })
        });
        const executionData = await executionResponse.json();
        if (!executionResponse.ok || !executionData.success) throw new Error(executionData.message || 'Failed to create execution');
        finalStatus = 'SCHEDULED';
        data.execution_id = executionData.execution_id;
    }
    await saveLocalRecommendation(payload, finalStatus, data);
    return { queued: false, data };
}

async function submitOrQueue(payload) {
    if (!navigator.onLine) {
        const record = await saveLocalRecommendation(payload, 'WAITING_TO_SYNC');
        return { queued: true, record };
    }
    try {
        return await postRecommendation(payload);
    } catch (error) {
        if (!navigator.onLine || error instanceof TypeError || error.status === 503) {
            const record = await saveLocalRecommendation(payload, 'WAITING_TO_SYNC', null, error);
            return { queued: true, record };
        }
        throw error;
    }
}

async function syncPending() {
    if (!navigator.onLine) return [];
    const pending = await db.spray_recommendations.where('status').equals('WAITING_TO_SYNC').toArray();
    const synced = [];
    for (const record of pending) {
        try {
            const result = await postRecommendation(record.detail);
            await db.spray_recommendations.delete([userId, record.id]);
            synced.push(result.data);
        } catch (error) {
            const transient = !navigator.onLine || error instanceof TypeError || error.status === 503;
            await db.spray_recommendations.update([userId, record.id], {
                status: transient ? 'WAITING_TO_SYNC' : 'FAILED_TO_SYNC',
                error: String(error),
                updated_at: new Date().toISOString()
            });
        }
    }
    return synced;
}

async function readRecommendations() {
    return db.spray_recommendations.where('user_id').equals(userId).toArray();
}

async function readRecommendation(id) {
    const key = typeof id === 'string' && !/^\d+$/.test(id) ? id : Number(id);
    return db.spray_recommendations.get([userId, key]);
}

async function discardRecommendation(id) {
    const record = await readRecommendation(id);
    if (!record || !['WAITING_TO_SYNC', 'FAILED_TO_SYNC'].includes(record.status)) {
        throw new Error('Only recommendations waiting to sync or failed to sync can be discarded.');
    }
    await db.spray_recommendations.delete([userId, record.id]);
    return record;
}

async function fetchInstructionDetails(ids) {
    const response = await fetch('/agri/spray/instructions/details', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ spray_ids: ids.map(Number) })
    });
    const data = await response.json();
    if (!response.ok || !data.success) {
        throw new Error(data.message || 'Failed to refresh spray instructions');
    }
    return data.items || [];
}

async function refreshInstructions(ids, force = true) {
    if (!navigator.onLine) {
        throw new Error('You are offline. Connect before refreshing the spray instruction.');
    }
    const uniqueIds = [...new Set(ids.map(Number).filter(Number.isFinite))];
    if (!uniqueIds.length) return [];
    if (!force) {
        const cached = await Promise.all(uniqueIds.map(readRecommendation));
        if (cached.every(record => record?.detail)) return cached;
    }
    const details = await fetchInstructionDetails(uniqueIds);
    const detailsById = new Map(details.map(item => [Number(item.id), item]));
    const missingIds = uniqueIds.filter(id => !detailsById.has(id));
    if (missingIds.length) {
        throw new Error(`The server did not return spray instruction details for: ${missingIds.join(', ')}`);
    }
    const refreshedAt = now();
    const updated = [];
    for (const id of uniqueIds) {
        const item = detailsById.get(id);
        const record = await readRecommendation(id);
        const next = {
            ...(record || { user_id: userId, id }),
            id, user_id: userId, refreshed_at: refreshedAt,
            modified_at: item.detail.header.modified_at || record?.modified_at || null,
            detail: item.detail
        };
        await db.spray_recommendations.put(next);
        updated.push(next);
    }
    return updated;
}

async function refreshInstruction(id, force = true) {
    const records = await refreshInstructions([id], force);
    return records[0] || null;
}

async function refreshRecommendations() {
    if (!navigator.onLine) {
        throw new Error('You are offline. Connect before refreshing recommendations.');
    }

    const response = await fetch('/agri/spray-recommendations', { credentials: 'same-origin' });
    const data = await response.json();
    if (!response.ok || !data.success) {
        throw new Error(data.message || 'Failed to refresh recommendations');
    }

    const existing = await readRecommendations();
    const localPending = existing.filter(record => ['WAITING_TO_SYNC', 'FAILED_TO_SYNC'].includes(record.status));
    const refreshedAt = now();
    const existingById = new Map(existing.map(record => [Number(record.id), record]));
    const records = (data.items || []).map(item => ({
        ...(existingById.get(Number(item.id)) || {}),
        user_id: userId,
        id: item.id,
        local_id: null,
        status: item.status || 'RECOMMENDED',
        created_at: item.start_date || item.end_date || new Date().toISOString(),
        updated_at: refreshedAt,
        refreshed_at: refreshedAt,
        spray_no: item.spray_no,
        spray_date: item.start_date || null,
        spray_week: item.week,
        description: item.description,
        warehouse_id: item.warehouse_id,
        warehouse_name: item.warehouse_name,
        execution_id: item.execution_id,
        block_no: item.block_no,
        farm_name: item.farm_name,
        finalised: item.finalised,
        modified_at: item.modified_at || null,
        backend: item
    }));

    const detailIds = records
        .filter(record => {
            const cached = existingById.get(Number(record.id));
            return !cached?.detail || cached.modified_at !== record.modified_at;
        })
        .map(record => Number(record.id));

    await db.spray_recommendations.bulkPut(records);
    if (detailIds.length) {
        await refreshInstructions(detailIds);
    }

    const serverIds = new Set(records.map(record => Number(record.id)));
    const staleIds = existing
        .filter(record => !['WAITING_TO_SYNC', 'FAILED_TO_SYNC'].includes(record.status))
        .filter(record => !serverIds.has(Number(record.id)))
        .map(record => [userId, record.id]);
    if (staleIds.length) {
        await db.spray_recommendations.bulkDelete(staleIds);
    }

    const hydrated = await Promise.all(records.map(record => readRecommendation(record.id)));
    if (hydrated.some(record => !record?.detail)) {
        throw new Error('One or more spray instructions could not be cached.');
    }
    await db.meta.put({ key: `spray_recommendations_refreshed:${userId}`, refreshed_at: refreshedAt });
    return [...hydrated, ...localPending];
}

async function recommendationRefreshTime() {
    const record = await db.meta.get(`spray_recommendations_refreshed:${userId}`);
    return record?.refreshed_at || null;
}

async function readExecutions() {
    return db.spray_executions.where('user_id').equals(userId).toArray();
}

async function fetchExecutionDetails(ids) {
    const response = await fetch('/agri/spray-executions/details', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ execution_ids: ids.map(Number) })
    });
    const data = await response.json();
    if (!response.ok || !data.success) {
        throw new Error(data.message || 'Failed to refresh spray executions');
    }
    return data.items || [];
}

async function refreshExecutions(force = false) {
    const existing = await readExecutions();
    const refreshKey = `spray_executions_refreshed:${userId}`;
    const refreshRecord = await db.meta.get(refreshKey);
    const refreshDue = await shouldRefresh('execution', refreshRecord?.refreshed_at, true);
    if (!force && !refreshDue) {
        if (existing.length) return existing;
        if (!navigator.onLine) throw new Error('You are offline and no spray executions are cached.');
        return existing;
    }
    if (!navigator.onLine) {
        if (existing.length) return existing;
        throw new Error('You are offline and no spray executions are cached.');
    }

    const response = await fetch('/agri/spray-executions/metadata', { credentials: 'same-origin' });
    const data = await response.json();
    if (!response.ok || !data.success) {
        throw new Error(data.message || 'Failed to refresh spray execution metadata');
    }

    const metadata = data.items || [];
    const existingById = new Map(existing.map(record => [Number(record.id), record]));
    const changedIds = metadata
        .filter(item => {
            const cached = existingById.get(Number(item.id));
            return !cached?.detail || !Object.prototype.hasOwnProperty.call(cached.detail, 'farm_text') ||
                String(cached.modified_at || '') !== String(item.modified_at || '');
        })
        .map(item => Number(item.id));

    const detailItems = [];
    for (let offset = 0; offset < changedIds.length; offset += 500) {
        detailItems.push(...await fetchExecutionDetails(changedIds.slice(offset, offset + 500)));
    }
    const detailsById = new Map(detailItems.map(item => [Number(item.id), item]));
    const missingIds = changedIds.filter(id => !detailsById.has(id));
    if (missingIds.length) {
        throw new Error(`The server did not return execution details for: ${missingIds.join(', ')}`);
    }

    const records = metadata.map(item => {
        const id = Number(item.id);
        const cached = existingById.get(id);
        const detail = detailsById.get(id);
        return {
            ...(cached || {}),
            user_id: userId,
            id,
            modified_at: item.modified_at,
            detail: detail || cached.detail,
            refreshed_at: now()
        };
    });
    await db.spray_executions.bulkPut(records);

    const serverIds = new Set(metadata.map(item => Number(item.id)));
    const staleKeys = existing
        .filter(record => !serverIds.has(Number(record.id)))
        .map(record => [userId, record.id]);
    if (staleKeys.length) await db.spray_executions.bulkDelete(staleKeys);
    await db.meta.put({ key: refreshKey, refreshed_at: now() });
    return records;
}

async function markRecommendationsScheduled(ids, executionId) {
    for (const id of ids) {
        await db.spray_recommendations.update([userId, Number(id)], {
            execution_id: executionId,
            status: 'SCHEDULED',
            updated_at: now()
        });
    }
}

async function lastRefreshes(projects = []) {
    const projectCache = await readProjects();
    const productCache = await readProducts();
    const methods = await readMethods();
    return {
        projects: projectCache?.refreshed_at || null,
        products: productCache.refreshed_at,
        methods: methods.length ? Math.min(...methods.map(item => item.refreshed_at)) : null
    };
}

const api = {
    fetchProjects,
    refreshProducts,
    refreshMethods,
    fetchMethods,
    productsForProjects,
    initializeData,
    submitOrQueue,
    syncPending,
    readRecommendations,
    readRecommendation,
    discardRecommendation,
    fetchInstructionDetails,
    refreshInstructions,
    refreshRecommendations,
    refreshInstruction,
    recommendationRefreshTime,
    readExecutions,
    refreshExecutions,
    markRecommendationsScheduled,
    lastRefreshes,
    readDeviceSettings,
    saveDeviceSettings,
    shouldRefresh,
    isFresh,
    cacheMaxAge: CACHE_MAX_AGE
};
window.SprayOffline = api;
if (readyResolver) readyResolver(api);
window.dispatchEvent(new CustomEvent('spray-offline-ready'));
function syncPendingRecommendations() {
    return syncPending()
        .then(records => {
            if (records.length) {
                window.dispatchEvent(new CustomEvent('spray-recommendations-synced', { detail: records }));
            }
            return records;
        })
        .catch(error => {
            console.error('Spray sync failed', error);
            return [];
        });
}
window.addEventListener('online', syncPendingRecommendations);
if (navigator.onLine) syncPendingRecommendations();
