// db.js
import Dexie from 'https://unpkg.com/dexie@4.2.1/dist/dexie.mjs';

export const db = new Dexie('fermesync-db-v1');

db.version(1).stores({
  meta: 'key',

  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
});

db.version(2).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: '[user_id+id], user_id, refreshed_at',
});

db.version(3).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: null,
});

db.version(4).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: null,
});

db.version(5).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: null,
  spray_product_catalog: 'stock_id, refreshed_at',
  spray_method_catalog: 'farm_id, refreshed_at'
}).upgrade(async transaction => {
  await transaction.table('spray_products').clear();
  await transaction.table('spray_methods').clear();
});

db.version(6).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: null,
  spray_product_catalog: 'stock_id, refreshed_at',
  spray_method_catalog: 'farm_id, refreshed_at',
  spray_executions: '[user_id+id], user_id, modified_at'
});

db.version(7).stores({
  meta: 'key',
  outbox: '++id, created_at, retry_count',
  notifications: 'id, created_at, read',
  grvDrafts: 'poNumber',
  spray_projects: 'id, refreshed_at',
  spray_products: '[catalog_key+stock_id], catalog_key, stock_id, refreshed_at',
  spray_methods: 'project_id, refreshed_at',
  spray_recommendations: '[user_id+id], user_id, status, created_at',
  spray_instructions: null,
  spray_product_catalog: 'stock_id, refreshed_at',
  spray_method_catalog: 'farm_id, refreshed_at',
  spray_executions: '[user_id+id], user_id, modified_at'
}).upgrade(async transaction => {
  await transaction.table('spray_projects').clear();
  await transaction.table('spray_recommendations').toCollection().modify(record => {
    const projects = record.detail?.projects;
    if (record.status === 'WAITING_TO_SYNC' &&
        (!Array.isArray(projects) || projects.some(project => !project.block_season_id))) {
      record.status = 'FAILED_TO_SYNC';
      record.error = 'This queued recommendation predates BlockSeason IDs. Recreate it with refreshed BlockSeason data.';
      record.updated_at = new Date().toISOString();
    }
  });
});

export async function generateNotification(UserId, Title, Message, EntityId, action_url = null) {
    fetch('/inventory/notifications/create_notification', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            UserId,
            Title,
            Message,
            EntityId,
            action_url
        })
    }).then(res => res.json())
      .then(data => {
          console.log("Notification generated", data);
      })
      .catch(err => {
          console.error("Failed to generate notification", err);
      });
}