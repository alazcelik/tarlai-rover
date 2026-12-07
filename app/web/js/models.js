// Offline AI model library: tracks which leaf-disease model is active, lists built-in
// and Colab packs from models/library.json, and stores user-imported ONNX models in IndexedDB.
//
// Works offline over http://, in Android WebView, and in single-file HTML bundles (window.assetUrl).
//
//   await ModelLib.list()                        -> catalog + custom models, with active flag
//   await ModelLib.active()                      -> currently active model entry (falls back to 'default')
//   await ModelLib.select(id)                    -> switch active model (persisted in Settings as 'aiModel')
//   await ModelLib.importCustom(onnxFile, json)  -> validate and save custom ONNX + metadata in IndexedDB
//   await ModelLib.remove(id)                    -> delete custom model from IndexedDB
//   await ModelLib.loadActiveBytes()             -> { id, meta, bytes: Uint8Array } for AI.load()
const ModelLib = (() => {
  const CATALOG_PATH = 'models/library.json';
  const DEFAULT_ONNX = 'models/leaf.onnx';
  const DEFAULT_META = 'models/leaf.json';
  const DB_NAME = 'tarlai-models';
  const DB_VERSION = 1;
  const STORE = 'models';

  // In single-file builds (tools/bundle.py), assetUrl() maps relative paths to embedded data URLs.
  const url = p => (typeof window.assetUrl === 'function' ? window.assetUrl(p) : p);

  // Fallback catalog used only if library.json cannot be fetched (e.g. unbundled file:// preview).
  const BUILTIN_FALLBACK = [
    {
      id: 'default',
      model: 'plantvillage-38-mobilenetv2',
      name: 'PlantVillage 38 (MobileNetV2)',
      tr_name: 'PlantVillage 38 (MobileNetV2)',
      description: 'Built-in offline model covering 38 classes across 14 crops.',
      tr_description: 'Dahili çevrimdışı model: 14 bitkide 38 hastalık ve sağlıklı yaprak sınıfı.',
      crops: 14,
      classCount: 38,
      sizeMB: 4.8,
      accuracy: '95.4%',
      status: 'installed',
      builtin: true,
      onnx: DEFAULT_ONNX,
      meta: DEFAULT_META,
    },
  ];

  let lastImportTs = 0;

  function getSavedId() {
    if (typeof Settings !== 'undefined' && typeof Settings.get === 'function') {
      return Settings.get('aiModel') || 'default';
    }
    try {
      return localStorage.getItem('tarlai.aiModel') || 'default';
    } catch (_) {
      return 'default';
    }
  }

  function setSavedId(id) {
    if (typeof Settings !== 'undefined' && typeof Settings.set === 'function') {
      Settings.set('aiModel', id);
      return;
    }
    try {
      localStorage.setItem('tarlai.aiModel', id);
    } catch (_) {}
  }

  // Open IndexedDB safely; returns null if IndexedDB is blocked or unavailable.
  function openDB() {
    return new Promise(resolve => {
      if (typeof indexedDB === 'undefined') return resolve(null);
      let req;
      try {
        req = indexedDB.open(DB_NAME, DB_VERSION);
      } catch (_) {
        return resolve(null);
      }
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE)) {
          db.createObjectStore(STORE, { keyPath: 'id' });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
      req.onblocked = () => resolve(null);
    });
  }

  async function idbGetAll() {
    const db = await openDB();
    if (!db) return [];
    return new Promise(resolve => {
      try {
        const tx = db.transaction(STORE, 'readonly');
        const req = tx.objectStore(STORE).getAll();
        req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : []);
        req.onerror = () => resolve([]);
        tx.oncomplete = () => db.close();
        tx.onerror = () => { db.close(); resolve([]); };
      } catch (_) {
        db.close();
        resolve([]);
      }
    });
  }

  async function idbGet(id) {
    const db = await openDB();
    if (!db) return null;
    return new Promise(resolve => {
      try {
        const tx = db.transaction(STORE, 'readonly');
        const req = tx.objectStore(STORE).get(id);
        req.onsuccess = () => resolve(req.result || null);
        req.onerror = () => resolve(null);
        tx.oncomplete = () => db.close();
        tx.onerror = () => { db.close(); resolve(null); };
      } catch (_) {
        db.close();
        resolve(null);
      }
    });
  }

  async function idbPut(record) {
    const db = await openDB();
    if (!db) throw new Error('Browser storage (IndexedDB) is not available in this context.');
    return new Promise((resolve, reject) => {
      try {
        const tx = db.transaction(STORE, 'readwrite');
        tx.objectStore(STORE).put(record);
        tx.oncomplete = () => { db.close(); resolve(record); };
        tx.onerror = () => { const err = tx.error; db.close(); reject(err || new Error('Failed to save model to IndexedDB.')); };
        tx.onabort = () => { const err = tx.error; db.close(); reject(err || new Error('Saving model to IndexedDB was aborted.')); };
      } catch (e) {
        db.close();
        reject(e);
      }
    });
  }

  async function idbDelete(id) {
    const db = await openDB();
    if (!db) return;
    return new Promise((resolve, reject) => {
      try {
        const tx = db.transaction(STORE, 'readwrite');
        tx.objectStore(STORE).delete(id);
        tx.oncomplete = () => { db.close(); resolve(); };
        tx.onerror = () => { const err = tx.error; db.close(); reject(err || new Error('Failed to delete model from IndexedDB.')); };
      } catch (e) {
        db.close();
        reject(e);
      }
    });
  }

  async function fetchCatalog() {
    try {
      const res = await fetch(url(CATALOG_PATH));
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      const items = Array.isArray(data) ? data : (Array.isArray(data && data.models) ? data.models : null);
      if (items && items.length) return items;
    } catch (e) {
      console.warn('ModelLib catalog fallback:', e && e.message || e);
    }
    return BUILTIN_FALLBACK;
  }

  function toListItem(raw, isCustom, activeId) {
    if (isCustom) {
      const meta = raw.meta || {};
      const sizeBytes = Number(raw.sizeBytes) || (raw.onnxBuffer ? raw.onnxBuffer.byteLength : 0);
      const name = raw.name || 'Custom model';
      const trName = meta.tr_name || meta.tr || name;
      const desc = raw.description || '';
      const trDesc = meta.tr_description || meta.desc_tr || desc;
      return {
        id: raw.id,
        name,
        tr_name: trName,
        tr: trName,
        description: desc,
        tr_description: trDesc,
        desc_tr: trDesc,
        crops: Number.isFinite(raw.crops) ? raw.crops : 0,
        classCount: Number.isFinite(raw.classCount) ? raw.classCount : 0,
        sizeMB: Math.round(sizeBytes / 1e5) / 10,
        accuracy: meta.accuracy || 'Custom',
        status: 'installed',
        installed: true,
        kind: 'custom',
        colab: false,
        builtin: false,
        active: raw.id === activeId,
        custom: true,
        colabUrl: null,
      };
    }
    const status = raw.status === 'installed' ? 'installed' : 'colab';
    const name = raw.name || raw.id;
    const trName = raw.tr_name || raw.tr || name;
    const desc = raw.description || '';
    const trDesc = raw.tr_description || raw.desc_tr || desc;
    return {
      id: raw.id,
      name,
      tr_name: trName,
      tr: trName,
      description: desc,
      tr_description: trDesc,
      desc_tr: trDesc,
      crops: Number.isFinite(raw.crops) ? raw.crops : 0,
      classCount: Number.isFinite(raw.classCount) ? raw.classCount : 0,
      sizeMB: Number.isFinite(raw.sizeMB) ? raw.sizeMB : 0,
      accuracy: raw.accuracy || '',
      status,
      installed: status === 'installed',
      kind: status === 'colab' ? 'colab' : 'builtin',
      colab: status === 'colab',
      builtin: !!raw.builtin,
      active: raw.id === activeId,
      custom: false,
      colabUrl: raw.colabUrl || null,
    };
  }

  async function list() {
    const [catalog, customs] = await Promise.all([fetchCatalog(), idbGetAll()]);
    const savedId = getSavedId();
    const installedIds = new Set();
    for (const c of catalog) if (c.status === 'installed') installedIds.add(c.id);
    for (const m of customs) if (m && m.id) installedIds.add(m.id);
    const activeId = installedIds.has(savedId) ? savedId : 'default';

    const sortedCustom = customs.slice().sort((a, b) => (b.addedAt || 0) - (a.addedAt || 0));
    return [
      ...catalog.map(c => toListItem(c, false, activeId)),
      ...sortedCustom.map(m => toListItem(m, true, activeId)),
    ];
  }

  async function active() {
    const items = await list();
    return items.find(m => m.active) || items.find(m => m.id === 'default') || items[0] || null;
  }

  async function select(id) {
    if (!id) throw new Error('Model id is required.');
    const items = await list();
    const found = items.find(m => m.id === id);
    if (!found) throw new Error('Model not found: ' + id);
    if (found.status !== 'installed') {
      throw new Error('This model is not installed yet. Train it in Colab and import the .onnx and .json files.');
    }
    setSavedId(id);
    return { ...found, active: true };
  }

  function readFileText(file) {
    if (typeof file.text === 'function') return file.text();
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || ''));
      r.onerror = () => reject(r.error || new Error('Could not read metadata file.'));
      r.readAsText(file);
    });
  }

  function readFileBuffer(file) {
    if (typeof file.arrayBuffer === 'function') return file.arrayBuffer();
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(r.result);
      r.onerror = () => reject(r.error || new Error('Could not read ONNX file.'));
      r.readAsArrayBuffer(file);
    });
  }

  async function importCustom(onnxFile, jsonFile) {
    if (!onnxFile) throw new Error('Please choose a .onnx model file.');
    if (!jsonFile) throw new Error('Please choose a .json model metadata file.');

    let text, onnxBuffer;
    try {
      [text, onnxBuffer] = await Promise.all([readFileText(jsonFile), readFileBuffer(onnxFile)]);
    } catch (e) {
      throw new Error('Could not read selected files: ' + (e && e.message || e));
    }

    if (!(onnxBuffer instanceof ArrayBuffer)) {
      if (ArrayBuffer.isView(onnxBuffer)) {
        onnxBuffer = onnxBuffer.buffer.slice(onnxBuffer.byteOffset, onnxBuffer.byteOffset + onnxBuffer.byteLength);
      } else {
        throw new Error('ONNX file could not be read as binary data.');
      }
    }
    if (onnxBuffer.byteLength <= 1000) {
      throw new Error('ONNX model file is too small (' + onnxBuffer.byteLength + ' bytes). Expected a valid .onnx model.');
    }

    let meta;
    try {
      meta = JSON.parse(text);
    } catch (e) {
      throw new Error('Metadata file is not valid JSON: ' + (e && e.message || e));
    }
    if (!meta || typeof meta !== 'object' || Array.isArray(meta)) {
      throw new Error('Metadata JSON must be an object.');
    }
    if (!Array.isArray(meta.classes) || meta.classes.length === 0) {
      throw new Error('Metadata JSON must include a non-empty "classes" array.');
    }

    for (let i = 0; i < meta.classes.length; i++) {
      const cls = meta.classes[i];
      if (!cls || typeof cls !== 'object') {
        throw new Error(`Invalid class entry at index ${i} in metadata JSON.`);
      }
      if (typeof cls.key !== 'string' || !cls.key.trim()) {
        throw new Error(`Class at index ${i} is missing a valid "key" string.`);
      }
      if (typeof cls.name !== 'string' || !cls.name.trim()) {
        throw new Error(`Class "${cls.key}" is missing a valid "name" string.`);
      }
      if (typeof cls.healthy !== 'boolean') {
        throw new Error(`Class "${cls.key}" must have a boolean "healthy" field.`);
      }
    }

    const distinctCrops = new Set(
      meta.classes
        .map(c => (typeof c.crop === 'string' ? c.crop.trim() : ''))
        .filter(Boolean)
    );

    let ts = Date.now();
    if (ts <= lastImportTs) ts = lastImportTs + 1;
    lastImportTs = ts;
    const id = 'custom-' + ts;

    const baseName = (onnxFile.name || '').replace(/\.onnx$/i, '').trim();
    const name = (typeof meta.name === 'string' && meta.name.trim()) ? meta.name.trim() : (baseName || 'Custom model');
    const description = (typeof meta.description === 'string' && meta.description.trim())
      ? meta.description.trim()
      : `Custom ONNX model (${meta.classes.length} classes${distinctCrops.size ? `, ${distinctCrops.size} crops` : ''}).`;

    const record = {
      id,
      name,
      description,
      version: String(meta.version || '1.0'),
      crops: distinctCrops.size,
      classCount: meta.classes.length,
      sizeBytes: onnxBuffer.byteLength,
      source: 'custom',
      addedAt: ts,
      meta,
      onnxBuffer,
    };

    await idbPut(record);
    setSavedId(id);
    return toListItem(record, true, id);
  }

  async function remove(id) {
    if (!id || id === 'default') throw new Error('The built-in default model cannot be removed.');
    const catalog = await fetchCatalog();
    if (catalog.some(c => c.id === id)) throw new Error('Built-in catalog entries cannot be removed.');
    await idbDelete(id);
    if (getSavedId() === id) setSavedId('default');
  }

  async function loadActiveBytes() {
    const savedId = getSavedId();
    if (savedId && savedId !== 'default') {
      const rec = await idbGet(savedId);
      if (rec && rec.meta && rec.onnxBuffer) {
        return {
          id: rec.id,
          meta: rec.meta,
          bytes: new Uint8Array(rec.onnxBuffer),
        };
      }
      // Saved custom model is gone; reset cleanly to default.
      setSavedId('default');
    }

    const catalog = await fetchCatalog();
    const def = catalog.find(c => c.id === 'default') || {};
    const metaPath = def.meta || DEFAULT_META;
    const onnxPath = def.onnx || DEFAULT_ONNX;

    const [meta, buf] = await Promise.all([
      fetch(url(metaPath)).then(r => {
        if (!r.ok) throw new Error(metaPath + ' ' + r.status);
        return r.json();
      }),
      fetch(url(onnxPath)).then(r => {
        if (!r.ok) throw new Error(onnxPath + ' ' + r.status);
        return r.arrayBuffer();
      }),
    ]);

    return {
      id: 'default',
      meta,
      bytes: new Uint8Array(buf),
    };
  }

  return { list, active, select, importCustom, remove, loadActiveBytes };
})();
