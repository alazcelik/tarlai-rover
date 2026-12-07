// Field layout, saved missions ("sessions") and settings.
// Everything is kept in the phone's / computer's localStorage, so it survives closing the app.

// ------------------------------------------------------------------ small helpers
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// Repeatable random numbers, so the demo history looks the same every time.
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ------------------------------------------------------------------ the field (metres)
// 5 crop rows running left-right. The rover drives in the lane just above each row,
// with the camera turned toward the row, and makes a U-turn at the end of every lane.
const FIELD = (() => {
  const W = 12, H = 7.2, ROWS = 5;
  const rowY = i => 1.2 + i * 1.3;           // centre line of crop row i
  const laneY = i => rowY(i) - 0.65;         // where the rover drives for row i
  const X0 = 0.9, X1 = 11.1, R = 0.65;       // lane start/end, U-turn radius

  // The planned route as a list of points, about every 10 cm.
  const pts = [];
  for (let i = 0; i < ROWS; i++) {
    const y = laneY(i), ltr = i % 2 === 0;
    const a = ltr ? X0 : X1, b = ltr ? X1 : X0;
    const n = Math.round(Math.abs(b - a) / 0.1);
    for (let k = 0; k <= n; k++) pts.push([a + (b - a) * k / n, y, i]);
    if (i < ROWS - 1) {           // half circle to the next lane
      const cx = b, cy = y + R;
      for (let k = 1; k < 20; k++) {
        const ang = -Math.PI / 2 + Math.PI * k / 20;
        pts.push([cx + (ltr ? 1 : -1) * R * Math.cos(ang), cy + R * Math.sin(ang), i]);
      }
    }
  }
  // Running distance along the route, so a distance can be turned into a position.
  const dist = [0];
  for (let k = 1; k < pts.length; k++) dist.push(dist[k - 1] + Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]));
  const length = dist[dist.length - 1];

  function at(d) {
    d = clamp(d, 0, length);
    let lo = 0, hi = dist.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (dist[m] <= d) lo = m; else hi = m; }
    const p = pts[lo], q = pts[hi], f = (d - dist[lo]) / ((dist[hi] - dist[lo]) || 1);
    return { x: p[0] + (q[0] - p[0]) * f, y: p[1] + (q[1] - p[1]) * f, row: p[2] + 1,
      heading: Math.atan2(q[1] - p[1], q[0] - p[0]) };
  }
  // Points of the route between two distances (for drawing).
  function slice(d0, d1) {
    const out = [];
    const a = at(d0); out.push([a.x, a.y]);
    for (let k = 0; k < pts.length; k++) if (dist[k] > d0 && dist[k] < d1) out.push([pts[k][0], pts[k][1]]);
    const b = at(d1); out.push([b.x, b.y]);
    return out;
  }
  return { W, H, ROWS, rowY, laneY, length, at, slice, start: { x: X0, y: laneY(0) } };
})();

// Soil moisture over the field: a smooth made-up pattern (wetter at one corner, a dry patch in row 4).
function soilAt(x, y, day = 0) {
  const base = 40 + 9 * Math.sin(x * 0.45 + day * 0.7) + 7 * Math.cos(y * 0.9 - x * 0.2)
    - 16 * Math.exp(-((x - 7) ** 2 + (y - 5.1) ** 2) / 4) - day * 1.2;
  return Math.round(clamp(base, 8, 72));
}

// ------------------------------------------------------------------ demo photos
// The demo rover has no camera, so its "photos" are parts of a few stock pictures.
// Each stop along the route always shows the same plant (so "same spot, earlier" makes sense).
const STOCK_MODE = {   // img name -> 'leaf' for close-up leaf pictures (default 'field')
  leaf_tomato_healthy_1: 'leaf',
  leaf_tomato_healthy_2: 'leaf',
  leaf_tomato_early_blight: 'leaf',
  leaf_tomato_late_blight: 'leaf',
  leaf_tomato_septoria: 'leaf',
  leaf_tomato_yellow_curl: 'leaf',
  leaf_pepper_healthy_1: 'leaf',
  leaf_pepper_healthy_2: 'leaf',
  leaf_pepper_bacterial_spot: 'leaf',
  leaf_potato_healthy: 'leaf',
  leaf_potato_early_blight: 'leaf',
  leaf_corn_healthy: 'leaf',
  leaf_corn_common_rust: 'leaf',
  leaf_corn_blight: 'leaf',
};
const STOCK = {
  trays: 'assets/photos/trays.jpg',
  corn: 'assets/photos/corn.jpg',
  hills: 'assets/photos/hills.jpg',
  pots: 'assets/photos/pots.jpg',
  rows: 'assets/photos/rows.jpg',
  leaf_tomato_healthy_1: 'assets/photos/leaf_tomato_healthy_1.jpg',
  leaf_tomato_healthy_2: 'assets/photos/leaf_tomato_healthy_2.jpg',
  leaf_tomato_early_blight: 'assets/photos/leaf_tomato_early_blight.jpg',
  leaf_tomato_late_blight: 'assets/photos/leaf_tomato_late_blight.jpg',
  leaf_tomato_septoria: 'assets/photos/leaf_tomato_septoria.jpg',
  leaf_tomato_yellow_curl: 'assets/photos/leaf_tomato_yellow_curl.jpg',
  leaf_pepper_healthy_1: 'assets/photos/leaf_pepper_healthy_1.jpg',
  leaf_pepper_healthy_2: 'assets/photos/leaf_pepper_healthy_2.jpg',
  leaf_pepper_bacterial_spot: 'assets/photos/leaf_pepper_bacterial_spot.jpg',
  leaf_potato_healthy: 'assets/photos/leaf_potato_healthy.jpg',
  leaf_potato_early_blight: 'assets/photos/leaf_potato_early_blight.jpg',
  leaf_corn_healthy: 'assets/photos/leaf_corn_healthy.jpg',
  leaf_corn_common_rust: 'assets/photos/leaf_corn_common_rust.jpg',
  leaf_corn_blight: 'assets/photos/leaf_corn_blight.jpg',
};
const DEMO_CROPS = [
  { ok: ['leaf_tomato_healthy_1', 'leaf_tomato_healthy_2'],
    bad: ['leaf_tomato_early_blight', 'leaf_tomato_late_blight', 'leaf_tomato_septoria', 'leaf_tomato_yellow_curl'] },
  { ok: ['leaf_pepper_healthy_1', 'leaf_pepper_healthy_2'],
    bad: ['leaf_pepper_bacterial_spot'] },
  { ok: ['leaf_potato_healthy'],
    bad: ['leaf_potato_early_blight'] },
  { ok: ['leaf_corn_healthy'],
    bad: ['leaf_corn_common_rust', 'leaf_corn_blight'] },
];
function stockFor(d, sessionSeed) {
  const r = rng(Math.round(d * 10) * 7919 + 13);        // same spot -> same plant ...
  const v = rng(Math.round(d * 10) * 104729 + sessionSeed * 7907);   // ... that changes a bit per visit
  const pick = (arr, u) => arr[Math.min(arr.length - 1, Math.floor(u * arr.length))];
  const row = FIELD.at(d).row;
  let img;

  if (sessionSeed === 104) {
    // Tomato rows: mostly healthy, with a disease cluster in rows 3–4.
    const bad = ['leaf_tomato_early_blight', 'leaf_tomato_late_blight', 'leaf_tomato_septoria', 'leaf_tomato_yellow_curl'];
    const ok = ['leaf_tomato_healthy_1', 'leaf_tomato_healthy_2'];
    const idx = Math.max(0, Math.round(d / 3) - 1);
    if ((row === 3 || row === 4) && d >= 30 && d <= 45) {
      img = bad[(idx - 9 + bad.length) % bad.length];
    } else {
      img = ok[(idx + (r() < 0.5 ? 0 : 1)) % ok.length];
    }
  } else if (sessionSeed === 103) {
    // Pepper bed: mostly healthy pepper leaves plus a bacterial spot patch.
    const ok = ['leaf_pepper_healthy_1', 'leaf_pepper_healthy_2'];
    const idx = Math.max(0, Math.round(d / 2.5) - 1);
    if ((row === 3 || row === 4) && d >= 30 && d <= 42.5) {
      img = 'leaf_pepper_bacterial_spot';
    } else {
      img = ok[(idx + (v() < 0.5 ? 0 : 1)) % ok.length];
    }
  } else if (sessionSeed === 102) {
    // Greenhouse trays: mostly healthy mix of tomato, pepper, and potato leaves with 2–3 diseased leaves.
    const ok = ['leaf_tomato_healthy_1', 'leaf_tomato_healthy_2', 'leaf_pepper_healthy_1', 'leaf_pepper_healthy_2', 'leaf_potato_healthy'];
    const idx = Math.max(0, Math.round(d / 4) - 1);
    if (idx === 3) img = 'leaf_potato_early_blight';
    else if (idx === 7) img = 'leaf_tomato_early_blight';
    else if (idx === 13) img = 'leaf_pepper_bacterial_spot';
    else {
      const hIdx = idx - (idx > 3 ? 1 : 0) - (idx > 7 ? 1 : 0);
      img = ok[hIdx % ok.length];
    }
  } else if (sessionSeed === 101) {
    // First test: corn + tomato leaves.
    const seq = [
      'leaf_corn_healthy', 'leaf_corn_common_rust', 'leaf_tomato_healthy_1',
      'leaf_corn_blight', 'leaf_corn_healthy', 'leaf_tomato_healthy_1', 'leaf_corn_common_rust',
    ];
    const idx = Math.max(0, Math.round(d / 3) - 1);
    img = seq[idx % seq.length];
  } else {
    // Live demo missions: ~65% healthy, ~35% diseased across Tomato, Pepper, Potato, Corn.
    let p = r();
    if (v() < 0.3) p = v();                             // sometimes the plant looks quite different this time
    const crop = pick(DEMO_CROPS, r());
    img = p < 0.65 ? pick(crop.ok, v()) : pick(crop.bad, v());
  }

  if (STOCK_MODE[img] === 'leaf') {
    const w = 0.84 + r() * 0.10, h = w;
    const jx = (v() - 0.5) * 0.6 * (1 - w), jy = (v() - 0.5) * 0.6 * (1 - h);
    return {
      img,
      crop: {
        x: clamp((1 - w) / 2 + jx, 0, 1 - w),
        y: clamp((1 - h) / 2 + jy, 0, 1 - h),
        w,
        h,
      },
    };
  }

  const w = 0.42 + r() * 0.22, h = w * 0.75 * 1.5;      // 4:3 window of a 3:2 picture
  const jx = (v() - .5) * 0.24, jy = (v() - .5) * 0.24;
  return { img, crop: { x: clamp(r() * (1 - w) + jx, 0, 1 - w), y: clamp(r() * (1 - h) + jy, 0, 1 - h), w, h } };
}

// ------------------------------------------------------------------ images + analysis cache
const Images = (() => {
  const cache = {};
  function load(src) {
    if (!cache[src]) cache[src] = new Promise((ok, fail) => {
      const im = new Image();
      if (/^https?:/.test(src) && !src.startsWith(location.origin)) im.crossOrigin = 'anonymous';
      im.onload = () => ok(im); im.onerror = fail; im.src = src;
    });
    return cache[src];
  }
  return { load };
})();

// Photo record -> thumbnail data URL + analysis (computed once, kept in memory).
const Photos = (() => {
  const thumbs = {}, results = {};
  const key = p => p.src ? p.src : p.img + ':' + [p.crop.x, p.crop.y, p.crop.w].map(v => v.toFixed(3)).join(',');
  const srcOf = p => p.src || STOCK[p.img];
  // Close-up leaf photos use the close-up method; wide field photos the field method.
  const modeOf = p => p.mode || (p.src || (STOCK_MODE[p.img] === 'leaf') ? 'leaf' : 'field');
  async function prepare(p) {
    const k = key(p);
    if (thumbs[k]) return;
    const im = await Images.load(srcOf(p));
    // Step 1: cut the leaves out of the background (js/segment.js), so soil, stones and shadows
    // are never counted as leaf damage. seg = {mask, w, h, coverage} or null if not available.
    let seg = null;
    if (typeof Segment !== 'undefined') { try { seg = await Segment.run(im, p.crop); } catch (e) { console.warn('Segment', e); } }
    // Step 2: colour check on the leaf pixels only.
    const r = Leaf.analyse(im, p.crop, modeOf(p), seg);
    r.seg = seg;
    // Step 3: the AI model (js/ai.js), if loaded, names the disease from the cut-out leaves. It adds r.ai = {...}.
    if (typeof AI !== 'undefined') { try { r.ai = await AI.classify(im, p.crop, seg); } catch (e) { console.warn('AI', e); } }
    results[k] = r;
    thumbs[k] = Leaf.draw(im, p.crop, 480, Math.round(480 * (p.crop ? (p.crop.h * im.naturalHeight) / (p.crop.w * im.naturalWidth) : im.naturalHeight / im.naturalWidth))).toDataURL('image/jpeg', .82);
  }
  function thumb(p) { return thumbs[key(p)] || ''; }
  async function big(p, colour) {
    const im = await Images.load(srcOf(p));
    if (colour) {
      const r = results[key(p)];
      let seg = r && r.seg;
      if (!r && typeof Segment !== 'undefined') { try { seg = await Segment.run(im, p.crop); } catch (e) { console.warn('Segment', e); } }
      return Leaf.colourMap(im, p.crop, r || Leaf.analyse(im, p.crop, modeOf(p), seg), 1200).toDataURL('image/jpeg', .85);
    }
    return Leaf.draw(im, p.crop, 1200, Math.round(1200 * (p.crop ? (p.crop.h * im.naturalHeight) / (p.crop.w * im.naturalWidth) : im.naturalHeight / im.naturalWidth))).toDataURL('image/jpeg', .88);
  }
  function result(p) { return results[key(p)]; }
  // Leaf cut-out picture (leaves on transparent/dark background), for the 'Leaf only' view.
  async function cutout(p, w = 1200) {
    const im = await Images.load(srcOf(p)); const r = results[key(p)];
    return typeof Segment !== 'undefined' && r && r.seg ? Segment.cutout(im, p.crop, r.seg, w) : null;
  }
  function clearCache() {
    for (const k of Object.keys(thumbs)) delete thumbs[k];
    for (const k of Object.keys(results)) delete results[k];
    if (typeof Sessions !== 'undefined') {
      for (const s of Sessions.all()) {
        for (const p of s.photos || []) {
          delete p.score;
          delete p.green;
          delete p.yellow;
          delete p.brown;
          delete p.cls;
          delete p.ai;
        }
      }
      Sessions.save();
    }
  }
  return { prepare, thumb, big, result, cutout, clearCache };
})();

// ------------------------------------------------------------------ settings
const Settings = (() => {
  const DEFAULTS = {
    theme: 'system', lang: 'tr', photoEvery: 3, soilEvery: 'stop', returnAt: 25,
    notifyBad: true, notifyDone: true, roverName: 'Tarlabot V2',
    mode: 'demo', address: '192.168.4.1:8000', demoSpeed: 4, demoOffline: false,
    soilCalibrated: Date.now() - 3 * 864e5, aiModel: 'default',
  };
  let s = { ...DEFAULTS, ...JSON.parse(localStorage.getItem('tarlai.settings') || '{}') };
  if (s.roverName === 'Field rover') s.roverName = DEFAULTS.roverName;   // old default name
  const subs = [];
  return {
    get: k => s[k],
    all: () => ({ ...s }),
    set(k, v) { s[k] = v; localStorage.setItem('tarlai.settings', JSON.stringify(s)); subs.forEach(f => f(k, v)); },
    on: f => subs.push(f),
    reset() { localStorage.removeItem('tarlai.settings'); s = { ...DEFAULTS }; },
  };
})();

// ------------------------------------------------------------------ sessions (missions)
// session = { id, name, start, end, dist, planned, photoEvery, status, day, photos:[...] }
// photo   = { id, n, t, d, x, y, row, soil, pan, note, img+crop (demo) or src (real rover),
//             score, green, yellow, brown, cls }
const Sessions = (() => {
  const SEED_VERSION = 2;
  let list = JSON.parse(localStorage.getItem('tarlai.sessions') || 'null');
  const subs = [];
  function save() { localStorage.setItem('tarlai.sessions', JSON.stringify(list)); subs.forEach(f => f()); }

  // Four earlier missions, made with the same rules as a live demo mission.
  function seed() {
    const now = new Date();
    const at = (daysAgo, h, m) => { const d = new Date(now); d.setDate(d.getDate() - daysAgo); d.setHours(h, m, 0, 0); return d.getTime(); };
    const defs = [
      { name: 'First test', start: at(8, 16, 12), until: .38, every: 3, day: 4 },
      { name: 'Greenhouse trays', start: at(6, 10, 30), until: 1, every: 4, day: 3 },
      { name: 'Pepper bed', start: at(4, 15, 5), until: 1, every: 2.5, day: 2 },
      { name: 'Tomato rows', start: at(2, 13, 48), until: 1, every: 3, day: 1 },
    ];
    return defs.map((d, i) => makeSession(d.name, d.start, d.until, d.every, d.day, 101 + i));
  }
  function makeSession(name, start, until, every, day, seedN) {
    const s = { id: 's' + seedN, name, start, end: 0, dist: 0, planned: FIELD.length, photoEvery: every,
      status: until >= 1 ? 'done' : 'stopped', day, photos: [] };
    const speed = 0.3, stopS = 6;   // m/s and seconds per stop, like the real rover
    const stops = Math.floor(FIELD.length * until / every);
    for (let k = 1; k <= stops; k++) {
      const d = k * every, p = FIELD.at(d);
      const st = stockFor(d, seedN);
      s.photos.push({ id: s.id + 'p' + k, n: k, t: start + (d / speed + k * stopS) * 1000, d, x: p.x, y: p.y, row: p.row,
        soil: soilAt(p.x, p.y, day), pan: Math.round(-60 + rng(k * 31 + seedN)() * 20), note: '', ...st });
    }
    s.dist = FIELD.length * until;
    s.end = start + (s.dist / speed + stops * stopS) * 1000;
    return s;
  }
  const isV1Seeds = arr => Array.isArray(arr) && arr.length > 0
    && !arr.some(s => (s.photos || []).some(p => p && p.src))
    && arr.some(s => (s.photos || []).some(p => p && (p.img === 'trays' || p.img === 'hills' || p.img === 'pots')));
  if (!list || (localStorage.getItem('tarlai.seedVersion') !== String(SEED_VERSION) && isV1Seeds(list))) {
    list = seed();
    localStorage.setItem('tarlai.seedVersion', String(SEED_VERSION));
    save();
  }

  return {
    all: () => list.slice().sort((a, b) => b.start - a.start),
    get: id => list.find(s => s.id === id),
    latest: () => list.slice().sort((a, b) => b.start - a.start)[0],
    add(s) { list.push(s); save(); },
    update(s) { const i = list.findIndex(x => x.id === s.id); if (i >= 0) list[i] = s; else list.push(s); save(); },
    remove(id) { list = list.filter(s => s.id !== id); save(); },
    removePhoto(sid, pid) { const s = this.get(sid); if (s) { s.photos = s.photos.filter(p => p.id !== pid); save(); } },
    save,
    on: f => subs.push(f),
    reset() { list = seed(); localStorage.setItem('tarlai.seedVersion', String(SEED_VERSION)); save(); },
    makeSession,
    allPhotos() { return list.flatMap(s => s.photos.map(p => ({ ...p, sid: s.id, sname: s.name }))); },
  };
})();

// Fill in score / colour split for every photo of a session (needs the pictures loaded).
async function analyseSession(s) {
  for (const p of s.photos) {
    await Photos.prepare(p);
    const r = Photos.result(p);
    if (r) {
      Object.assign(p, { score: r.score, green: r.green, yellow: r.yellow, brown: r.brown, cls: r.cls });
      if (r.ai) { p.ai = r.ai; if (typeof AI !== 'undefined' && AI.combine) p.cls = AI.combine(p.cls, r.ai); }
    }
  }
  return s;
}

function sessionStats(s) {
  const ph = s.photos.filter(p => p.score != null);
  const ok = ph.filter(p => p.cls === 'ok').length, mid = ph.filter(p => p.cls === 'mid').length, bad = ph.filter(p => p.cls === 'bad').length;
  const avg = ph.length ? Math.round(ph.reduce((a, p) => a + p.score, 0) / ph.length) : null;
  const soils = s.photos.map(p => p.soil).filter(v => v != null);
  const soilAvg = soils.length ? Math.round(soils.reduce((a, b) => a + b, 0) / soils.length) : null;
  const driest = s.photos.filter(p => p.soil != null).sort((a, b) => a.soil - b.soil)[0];
  return { n: s.photos.length, ok, mid, bad, avg, soilAvg, driest };
}

// Plain-words remark for a photo, from its neighbours and the row's soil.
function insight(s, p) {
  const out = [];
  const near = s.photos.filter(q => q !== p && q.row === p.row && Math.abs(q.d - p.d) <= 7 && q.score != null);
  if (near.length && p.score != null) {
    const avg = near.reduce((a, q) => a + q.score, 0) / near.length;
    if (p.score < avg - 10) out.push(p.yellow >= p.brown ? 'More yellow than the plants around it.' : 'More brown than the plants around it.');
    else if (p.score > avg + 10) out.push('Healthier than the plants around it.');
  }
  const row = s.photos.filter(q => q.row === p.row && q.soil != null);
  if (row.length > 1 && p.soil != null) {
    const ra = Math.round(row.reduce((a, q) => a + q.soil, 0) / row.length);
    if (p.soil < ra - 5) out.push(['Soil here is drier than the row average ({v}).', { v: ra }]);
    else if (p.soil > ra + 5) out.push(['Soil here is wetter than the row average ({v}).', { v: ra }]);
  }
  if (p.cls === 'mid' || p.cls === 'bad') out.push(p.soil != null && p.soil < 30 ? 'Check again after watering.' : 'Have a closer look at this plant.');
  return out;
}

// Earlier photos of the same spot (same place on the route, other missions).
function sameSpot(p, sid) {
  return Sessions.all().filter(s => s.id !== sid).flatMap(s => s.photos.filter(q => Math.abs(q.d - p.d) < 0.6).map(q => ({ ...q, sid: s.id, start: s.start })))
    .sort((a, b) => a.t - b.t);
}

// ------------------------------------------------------------------ GPS
// Where the demo field is on Earth: a farm plot on the Konya plain (Türkiye).
// Field metres (x to the east along the rows, y to the south) -> latitude / longitude.
// The real rover will send real GPS positions instead.
const FIELD_GEO = {
  lat: 37.94215, lon: 32.55870,          // field corner (x = 0, y = 0)
  rotDeg: 12,                            // the rows run 12 degrees north of east
  toLatLon(x, y) {
    const a = this.rotDeg * Math.PI / 180;
    const east = x * Math.cos(a) + y * Math.sin(a), north = x * Math.sin(a) - y * Math.cos(a);
    return [this.lat + north / 111320, this.lon + east / (111320 * Math.cos(this.lat * Math.PI / 180))];
  },
};
