// AI leaf-disease check, run right here on the phone / computer (no internet, no server).
//
// The model (models/leaf.onnx) was trained on photos of healthy and sick leaves. It looks at one picture
// and says how likely each disease in models/leaf.json is. We run it with onnxruntime-web
// (vendor/ort/, a WebAssembly build of Microsoft's ONNX Runtime).
//
//   await AI.load()                     -> true if the model is ready, false if it could not start
//   await AI.classify(img, crop, seg)   -> {key, crop, name, healthy, conf, top:[{key,name,conf}x3], model} or null
//   AI.combine(colourCls, ai)           -> final 'ok' | 'mid' | 'bad' | 'none' (colour check + AI together)
//   AI.label(ai)  AI.cropName(ai)  AI.advice(ai)   -> text in the current language
//
// If anything goes wrong (old phone without WebAssembly SIMD, files missing, page opened from disk)
// classify() just returns null and the app keeps working with the colour check alone.
const AI = (() => {
  const MODEL = 'models/leaf.onnx', META = 'models/leaf.json';
  const WASM = 'vendor/ort/ort-wasm-simd.wasm';
  // In the one-file builds (tools/bundle.py) the files live inside the page; assetUrl() finds them.
  const url = p => (typeof window.assetUrl === 'function' ? window.assetUrl(p) : p);

  let meta = null, session = null, loading = null, gen = 0, wasmPath = null;
  let queue = Promise.resolve();          // the model runs one picture at a time
  let cache = new WeakMap();              // picture -> Map(crop -> result)
  const api = { ready: false, error: null, meta: null, ms: 0 };

  // Data URLs (one-file build) are turned into blob: URLs, which every browser can fetch and compile.
  async function fetchable(u) {
    if (!u.startsWith('data:')) return u;
    const blob = await (await fetch(u)).blob();
    return URL.createObjectURL(new Blob([blob], { type: 'application/wasm' }));
  }

  async function start(myGen) {
    if (typeof ort === 'undefined') throw new Error('onnxruntime-web not loaded');
    // One thread: the multi-thread build needs special web server headers that the app does not have.
    ort.env.wasm.numThreads = 1;
    ort.env.wasm.proxy = false;
    ort.env.wasm.initTimeout = 30000;
    // Tell ORT exactly where its .wasm file is (we only ship the SIMD build, which every phone since ~2021 runs).
    if (!wasmPath) wasmPath = await fetchable(url(WASM));
    ort.env.wasm.wasmPaths = { 'ort-wasm-simd.wasm': wasmPath };

    let m, bytes;
    if (typeof ModelLib !== 'undefined' && ModelLib.loadActiveBytes) {
      const active = await ModelLib.loadActiveBytes();
      if (!active || !active.meta || !active.bytes) throw new Error('No active AI model');
      m = active.meta;
      bytes = active.bytes;
    } else {
      [m, bytes] = await Promise.all([
        fetch(url(META)).then(r => { if (!r.ok) throw new Error('leaf.json ' + r.status); return r.json(); }),
        fetch(url(MODEL)).then(r => { if (!r.ok) throw new Error('leaf.onnx ' + r.status); return r.arrayBuffer(); }),
      ]);
    }
    if (myGen !== gen) return false;
    const buf = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
    const nextSession = await ort.InferenceSession.create(buf, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
    if (myGen !== gen) {
      try { await nextSession?.release?.(); } catch (_) {}
      return false;
    }
    meta = m;
    session = nextSession;
    api.ready = true; api.error = null; api.meta = meta;
    return true;
  }

  // Start the model once; everyone who asks waits for the same start.
  function load() {
    if (!loading) {
      const myGen = gen;
      api.error = null;
      loading = start(myGen).catch(e => {
        if (myGen === gen) {
          api.ready = false;
          api.error = String(e && e.message || e);
          console.warn('AI not available:', api.error);
        }
        return false;
      });
    }
    return loading;
  }

  async function reload() {
    gen++;
    try { await queue; } catch (_) {}
    loading = null;
    cache = new WeakMap();
    api.ready = false; api.error = null; api.meta = null; api.ms = 0;
    meta = null;
    try { await session?.release?.(); } catch (_) {}
    session = null;
    return load();
  }

  // The leaf mask (w x h numbers, 0/1 or 0-255) as a small canvas whose see-through-ness is the mask.
  function maskCanvas(seg) {
    const { mask, w, h } = seg;
    let big = false;
    for (let i = 0; i < mask.length; i++) if (mask[i] > 1) { big = true; break; }
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const g = c.getContext('2d'), d = g.createImageData(w, h);
    for (let i = 0; i < w * h; i++) d.data[i * 4 + 3] = big ? mask[i] : mask[i] * 255;
    g.putImageData(d, 0, 0);
    return c;
  }

  // ---------------------------------------------------------------- picture -> numbers
  // Same steps as in training: take the (cropped) picture, black out everything that is not leaf,
  // cut the biggest square from its middle, shrink it to size x size, then scale every colour value
  // with the training mean / std.
  function tensorFrom(img, crop, seg) {
    const inp = meta.input || {}, S = inp.size || 224;
    const mean = inp.mean || [0.485, 0.456, 0.406], std = inp.std || [0.229, 0.224, 0.225];
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    let sx = 0, sy = 0, sw = W, sh = H;
    if (crop) { sx = crop.x * W; sy = crop.y * H; sw = crop.w * W; sh = crop.h * H; }

    // 1. The cropped photo on its own canvas, short side = S (a little extra detail is not needed).
    const k = S / Math.min(sw, sh);
    const rw = Math.max(1, Math.round(sw * k)), rh = Math.max(1, Math.round(sh * k));
    const r = document.createElement('canvas');
    r.width = rw; r.height = rh;
    const rg = r.getContext('2d');
    rg.imageSmoothingQuality = 'high';
    rg.drawImage(img, sx, sy, sw, sh, 0, 0, rw, rh);
    // 2. Leaf mask from js/segment.js: everything that is not leaf becomes BLACK, exactly like the
    //    "segmented" training photos. So soil, stones and shadows can never look like a disease.
    if (seg && seg.mask && inp.mask !== false) {
      rg.globalCompositeOperation = 'destination-in';     // keep the photo only where the mask is
      rg.drawImage(maskCanvas(seg), 0, 0, rw, rh);          // the mask is stretched to the canvas size
      rg.globalCompositeOperation = 'destination-over';   // and paint black behind the cut-out
      rg.fillStyle = '#000'; rg.fillRect(0, 0, rw, rh);
      rg.globalCompositeOperation = 'source-over';
    }
    // 3. 'center-crop' (default): the biggest square from the middle, shrunk to S x S.
    //    'stretch': the whole picture squeezed to S x S.
    let cx = 0, cy = 0, cw = rw, chh = rh;
    if (inp.resize !== 'stretch') { const side = Math.min(rw, rh); cx = (rw - side) / 2; cy = (rh - side) / 2; cw = chh = side; }
    const c = document.createElement('canvas');
    c.width = c.height = S;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingQuality = 'high';
    g.drawImage(r, cx, cy, cw, chh, 0, 0, S, S);
    const px = g.getImageData(0, 0, S, S).data;
    const n = S * S, out = new Float32Array(3 * n);
    const nhwc = inp.layout === 'NHWC';
    for (let i = 0; i < n; i++) {
      for (let ch = 0; ch < 3; ch++) {
        const v = (px[i * 4 + ch] / 255 - mean[ch]) / std[ch];
        if (nhwc) out[i * 3 + ch] = v; else out[ch * n + i] = v;   // NCHW: all red, then all green, then all blue
      }
    }
    return new ort.Tensor('float32', out, nhwc ? [1, S, S, 3] : [1, 3, S, S]);
  }

  // Raw model scores -> chances that add up to 1.
  function softmax(a) {
    const max = Math.max(...a), e = Array.from(a, v => Math.exp(v - max)), sum = e.reduce((x, y) => x + y, 0);
    return e.map(v => v / sum);
  }

  async function run(img, crop, seg) {
    const t0 = performance.now();
    const feeds = { [session.inputNames[0]]: tensorFrom(img, crop, seg) };
    const res = await session.run(feeds);
    const prob = softmax(res[session.outputNames[0]].data);
    const order = prob.map((p, i) => i).sort((a, b) => prob[b] - prob[a]);
    const C = meta.classes, best = C[order[0]];
    api.ms = Math.round(performance.now() - t0);
    return {
      key: best.key, crop: best.crop, name: best.name, healthy: !!best.healthy,
      conf: Math.round(prob[order[0]] * 1000) / 1000,
      top: order.slice(0, 3).map(i => ({ key: C[i].key, name: C[i].name, healthy: !!C[i].healthy, conf: Math.round(prob[i] * 1000) / 1000 })),
      model: meta.model || 'leaf',
    };
  }

  // ---------------------------------------------------------------- public
  // Below this share of leaf pixels there is nothing for the AI to look at.
  const MIN_LEAF = 0.03;
  const NO_LEAF = () => ({ key: 'no_leaf', crop: null, name: 'No leaf found', healthy: null, conf: 0, top: [], model: meta ? meta.model : 'leaf' });

  // img: a loaded <img>; crop: {x,y,w,h} as fractions or null; seg: leaf mask from Segment.run() or null.
  async function classify(img, crop, seg) {
    if (!img || !(await load())) return null;
    if (seg && seg.coverage != null && seg.coverage < MIN_LEAF) return NO_LEAF();
    const ck = (crop ? [crop.x, crop.y, crop.w, crop.h].map(v => (+v).toFixed(4)).join(',') : 'all') + (seg && seg.mask ? ':leaf' : '');
    let m = cache.get(img);
    if (!m) cache.set(img, m = new Map());
    if (!m.has(ck)) {
      // queue: the WebAssembly model can only work on one picture at a time
      const job = queue.then(() => run(img, crop, seg));
      queue = job.catch(() => {});
      m.set(ck, job.catch(e => { console.warn('AI classify', e); return null; }));
    }
    return m.get(ck);
  }

  // The colour check and the AI each see different things: colour notices yellow/brown leaves,
  // the AI recognises the pattern of a disease (spots, mould, curl) even while the leaf is still green.
  // Rule:
  //  - no plant in the photo ('none'): the AI cannot help, keep 'none';
  //  - the AI is fairly sure of a disease (60 %+): at least "check this plant" ('mid'),
  //    and 'bad' if it is very sure (85 %+) or the colours already looked bad;
  //  - the AI says healthy: we never upgrade a photo on that alone (a fooled AI must not hide a yellow plant),
  //    so the colour result stays as it is;
  //  - an unsure AI (below 60 %) changes nothing.
  //  - "no leaf found" (no_leaf): there is no plant to judge, so 'none'.
  function combine(colourCls, ai) {
    if (ai && ai.key === 'no_leaf') return 'none';
    if (!ai || !colourCls || colourCls === 'none') return colourCls;
    if (!ai.healthy && ai.conf >= 0.6) return (ai.conf >= 0.85 || colourCls === 'bad') ? 'bad' : 'mid';
    return colourCls;
  }

  const classOf = key => meta && meta.classes.find(c => c.key === key);
  // Disease name in the current language. Healthy classes read "Looks healthy".
  function label(ai) {
    if (!ai) return '';
    if (ai.key === 'no_leaf') return t('No leaf found');
    if (ai.healthy) return t('Looks healthy');
    const c = classOf(ai.key);
    if (lang() === 'tr' && c && c.tr) return c.tr;
    return t((c && c.name) || ai.name);
  }
  // Name for an item of ai.top, with its crop, because the same disease exists on several crops:
  // "Tomato · Early blight", "Healthy tomato".
  function topLabel(x) {
    const c = classOf(x.key) || x;
    if (x.healthy || c.healthy) return t('Healthy {crop}', { crop: cropWord(c.crop).toLocaleLowerCase(lang() === 'tr' ? 'tr' : 'en') });
    const name = lang() === 'tr' && c.tr ? c.tr : t(c.name || x.name);
    return c.crop ? cropWord(c.crop) + ' · ' + name : name;
  }
  function cropWord(crop) { return crop ? t(crop) : ''; }
  function cropName(ai) { return ai ? cropWord(ai.crop || (classOf(ai.key) || {}).crop) : ''; }
  function advice(ai) {
    const c = ai && classOf(ai.key);
    if (!c) return '';
    return (lang() === 'tr' ? c.advice_tr : '') || (lang() === 'tr' ? t(c.advice || '') : c.advice) || '';
  }
  // Is the AI sure enough to show its answer as the main result?
  const sure = ai => !!ai && ai.key !== 'no_leaf' && ai.conf >= 0.5;
  // Did the AI find a disease it is fairly sure about? (used for the red chips and "Diseases found")
  const sick = ai => !!ai && ai.healthy === false && ai.key !== 'no_leaf' && ai.conf >= 0.5;
  // Short text for chips: "Early blight" or "Looks healthy".
  const chip = ai => ai ? label(ai) : '';

  // ---------------------------------------------------------------- small pieces of HTML shared by the screens
  // Look of the result: sick (red), ok (green), unsure (grey: the AI is below 50 %), none (no leaf).
  function kind(ai) {
    if (!ai) return '';
    if (ai.key === 'no_leaf') return 'none';
    if (!sure(ai)) return 'unsure';
    return ai.healthy ? 'ok' : 'sick';
  }
  const ICON = { sick: 'coronavirus', ok: 'eco', unsure: 'help', none: 'hide_image' };
  // A rounded chip "Early blight 93%" to put next to a leaf score. Styled by .ai-chip in the screen CSS.
  // opts.conf = false hides the percentage.
  function chipHtml(ai, opts = {}) {
    if (!ai) return '';
    const k = kind(ai);
    const name = k === 'unsure' ? t('Not sure') : label(ai);
    const c = k !== 'none' && opts.conf !== false ? ` <b class="num">${pct(Math.round(ai.conf * 100))}</b>` : '';
    return `<span class="ai-chip ${k}" title="${esc(t('AI guess from the photo'))}"><span class="i">${ICON[k]}</span><span class="ai-n">${esc(name)}</span>${c}</span>`;
  }
  // The full "Diagnosis" card (photo viewer, Studio detail). coverage = share of the photo that is leaf (0-1) or null.
  // Styled by .ai-card in the screen CSS.
  function cardHtml(ai, coverage) {
    const leafLine = coverage != null
      ? `<p class="ai-leaf"><span class="i">content_cut</span>${t('Analysed: leaf area only ({pct} of photo)', { pct: pct(Math.round(coverage * 100)) })}</p>` : '';
    const head = `<div class="ai-head"><span class="ai-lab"><span class="i">biotech</span>${t('Diagnosis')}</span><span class="ai-tag">${t('AI')}</span></div>`;
    if (!ai) {
      return `<section class="ai-card off">${head}
        <p class="ai-wait">${api.error ? t('The AI model could not start on this device. The colour check still works.') : t('The AI is looking at this photo…')}</p></section>`;
    }
    const k = kind(ai);
    if (k === 'none') {
      return `<section class="ai-card none">${head}
        <div class="ai-main"><span class="ai-ic"><span class="i">hide_image</span></span>
          <div><b class="ai-name">${t('No leaf found in this photo')}</b><small>${t('The AI only looks at leaves. Point the camera at the plant and try again.')}</small></div></div>
        ${leafLine}</section>`;
    }
    const conf = Math.round(ai.conf * 100);
    const crop = cropName(ai);
    const adv = advice(ai);
    const alts = (ai.top || []).slice(0, 3).map((x, i) => `
      <li class="${i === 0 ? 'first' : ''}"><span class="ai-alt">${esc(topLabel(x))}</span>
        <i class="ai-mini"><i style="width:${Math.max(2, Math.round(x.conf * 100))}%"></i></i><b class="num">${pct(Math.round(x.conf * 100))}</b></li>`).join('');
    return `<section class="ai-card ${k}">${head}
      <div class="ai-main"><span class="ai-ic"><span class="i">${ICON[k]}</span></span>
        <div><b class="ai-name">${esc(k === 'unsure' ? t('Not sure') : label(ai))}</b>
        <small>${k === 'unsure' ? t('Best guess: {name}', { name: esc(topLabel(ai)) }) : (crop ? esc(t('Crop: {crop}', { crop })) : '')}</small></div></div>
      <div class="ai-conf"><span>${t('Confidence')}</span><i class="ai-bar"><i style="width:${conf}%"></i></i><b class="num">${pct(conf)}</b></div>
      ${alts ? `<div class="ai-sub">${t('Other possibilities')}</div><ol class="ai-top">${alts}</ol>` : ''}
      ${adv && k !== 'unsure' ? `<p class="ai-adv"><span class="i">tips_and_updates</span><span>${esc(adv)}</span></p>` : ''}
      ${leafLine}
      <p class="ai-honest"><span class="i">info</span>${t('AI guess from the photo – check the plant yourself.')}</p>
    </section>`;
  }

  function diseaseCounts(photos) {
    const counts = new Map();
    for (const p of photos || []) {
      const ai = p && p.ai;
      if (!sick(ai)) continue;
      const k = ai.key;
      const cur = counts.get(k);
      if (cur) cur.count++;
      else counts.set(k, { key: k, label: label(ai), crop: cropName(ai), count: 1 });
    }
    return [...counts.values()].sort((a, b) => b.count - a.count);
  }
  function status() {
    return { ready: api.ready, error: api.error, ms: api.ms, meta: api.meta };
  }

  return Object.assign(api, { load, reload, classify, combine, label, topLabel, cropName, advice, sure, sick, chip, kind, chipHtml, cardHtml, diseaseCounts, status, MIN_LEAF });
})();
