import { openDB } from 'idb';

const DB_NAME = 'agriconnect-offline-db';
const STORE_NAME = 'sync_queue';

async function getDB() {
  return openDB(DB_NAME, 1, {
    upgrade(db) {
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'client_request_id' });
      }
    },
  });
}

export async function enqueueOfflineAction(endpoint, payload) {
  const db = await getDB();
  const record = {
    client_request_id: crypto.randomUUID(),
    endpoint,
    payload: { ...payload, created_offline: true },
    queued_at: new Date().toISOString(),
  };
  record.payload.client_request_id = record.client_request_id;
  await db.put(STORE_NAME, record);
  return record;
}

export async function getQueuedActions() {
  const db = await getDB();
  return db.getAll(STORE_NAME);
}

export async function flushOfflineQueue(axiosClient) {
  if (!navigator.onLine) return 0;
  const db = await getDB();
  const items = await db.getAll(STORE_NAME);
  let syncedCount = 0;

  for (const item of items) {
    try {
      await axiosClient.post(item.endpoint, item.payload);
      await db.delete(STORE_NAME, item.client_request_id);
      syncedCount++;
    } catch (err) {
      if (!err.response) break;
      await db.delete(STORE_NAME, item.client_request_id);
    }
  }
  return syncedCount;
}
