// IndexedDB Wrapper for Offline Storage
class LocalDB {
  constructor() {
    this.dbName = 'CitasMedicasDB';
    this.version = 1;
    this.db = null;
  }

  async init() {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(this.dbName, this.version);

      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        this.db = request.result;
        resolve(this.db);
      };

      request.onupgradeneeded = (event) => {
        const db = event.target.result;

        // Store for patients
        if (!db.objectStoreNames.contains('pacientes')) {
          const pacientesStore = db.createObjectStore('pacientes', { keyPath: 'id' });
          pacientesStore.createIndex('nombre', 'nombre', { unique: false });
          pacientesStore.createIndex('email', 'email', { unique: false });
        }

        // Store for appointments
        if (!db.objectStoreNames.contains('citas')) {
          const citasStore = db.createObjectStore('citas', { keyPath: 'id' });
          citasStore.createIndex('fechaHora', 'fechaHora', { unique: false });
          citasStore.createIndex('paciente', 'paciente', { unique: false });
          citasStore.createIndex('estado', 'estado', { unique: false });
        }

        // Store for sync queue (pending operations)
        if (!db.objectStoreNames.contains('sync_queue')) {
          db.createObjectStore('sync_queue', { keyPath: 'id', autoIncrement: true });
        }

        // Store for user session
        if (!db.objectStoreNames.contains('user_session')) {
          db.createObjectStore('user_session', { keyPath: 'id' });
        }
      };
    });
  }

  // Generic CRUD operations
  async add(storeName, data) {
    const tx = this.db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.add(data);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  async put(storeName, data) {
    const tx = this.db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.put(data);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  async get(storeName, id) {
    const tx = this.db.transaction(storeName, 'readonly');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.get(id);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  async getAll(storeName) {
    const tx = this.db.transaction(storeName, 'readonly');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.getAll();
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  async delete(storeName, id) {
    const tx = this.db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.delete(id);
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  async clear(storeName) {
    const tx = this.db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    return new Promise((resolve, reject) => {
      const request = store.clear();
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  // Sync queue operations
  async addToSyncQueue(operation) {
    return this.add('sync_queue', {
      operation: operation.type,
      collection: operation.collection,
      data: operation.data,
      timestamp: Date.now()
    });
  }

  async getSyncQueue() {
    return this.getAll('sync_queue');
  }

  async clearSyncQueue() {
    return this.clear('sync_queue');
  }
}

// Global instance
const localDB = new LocalDB();

// Initialize on load
if (typeof window !== 'undefined') {
  window.addEventListener('load', async () => {
    try {
      await localDB.init();
      console.log('✅ IndexedDB initialized');
    } catch (error) {
      console.error('❌ Error initializing IndexedDB:', error);
    }
  });
}
