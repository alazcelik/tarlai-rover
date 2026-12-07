// Leaf cut-out (segmentation) in the browser: fast JavaScript port of ai/leafmask.py.
// Cuts out green/yellow leaf regions at ~192 px, closes small disease-spot gaps, fills
// interior holes, and removes tiny specks so soil and sky never confuse Leaf or AI.
//
//   await Segment.run(img, crop)            -> { mask: Uint8Array(w * h) 0/1, w, h, coverage, method: 'colour' }
//   Segment.cutout(img, crop, seg, outW)    -> JPEG data URL on dark #0A120D background (or null)
//   Segment.clearCache()                    -> resets cached masks
const Segment = (() => {
  const WORK = 192;
  const HUE_MIN = 22, HUE_MAX = 95;
  const SAT_MIN = 45, VAL_MIN = 35;
  const MIN_PART = 0.01;
  const BG_COLOUR = '#0A120D';

  let cache = new WeakMap();   // img -> Map(cropKey, seg)

  function cropKey(crop) {
    if (!crop) return 'all';
    return [crop.x, crop.y, crop.w, crop.h].map(v => (+v).toFixed(4)).join(',');
  }

  // Draw the cropped part of `img` onto a new w x h canvas.
  function drawCrop(img, crop, w, h, readFrequently = false) {
    const cv = document.createElement('canvas');
    cv.width = w; cv.height = h;
    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    const ctx = cv.getContext('2d', readFrequently ? { willReadFrequently: true } : undefined);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, c.x * W, c.y * H, c.w * W, c.h * H, 0, 0, w, h);
    return cv;
  }

  // Elliptical structuring element offsets matching cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)).
  function ellipseOffsets(k) {
    const r = (k - 1) >> 1;
    const off = [];
    for (let dy = -r; dy <= r; dy++) {
      const dxMax = r ? Math.round(r * Math.sqrt(Math.max(0, 1 - (dy * dy) / (r * r)))) : 0;
      for (let dx = -dxMax; dx <= dxMax; dx++) off.push(dx, dy);
    }
    return off;
  }

  // OpenCV-style HSV leaf mask + morphological close + hole fill + speck removal.
  function buildMask(data, w, h) {
    const n = w * h;
    const mask = new Uint8Array(n);

    // 1. Leaf-coloured pixels (H 0-180, S 0-255, V 0-255).
    for (let i = 0; i < n; i++) {
      const r = data[i * 4], g = data[i * 4 + 1], b = data[i * 4 + 2];
      const max = r > g ? (r > b ? r : b) : (g > b ? g : b);
      if (max < VAL_MIN) continue;
      const min = r < g ? (r < b ? r : b) : (g < b ? g : b);
      const d = max - min;
      if (!d) continue;
      const s = (d / max) * 255;
      if (s < SAT_MIN) continue;
      let hh;
      if (max === r) hh = ((g - b) / d) % 6;
      else if (max === g) hh = (b - r) / d + 2;
      else hh = (r - g) / d + 4;
      hh *= 30;
      if (hh < 0) hh += 180;
      if (hh >= HUE_MIN && hh <= HUE_MAX) mask[i] = 1;
    }

    // 2. Morphological closing (dilate then erode) with an elliptical kernel.
    const k = Math.max(3, Math.round(Math.min(w, h) * 0.03) | 1);
    const off = ellipseOffsets(k);
    const dil = new Uint8Array(n);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      for (let x = 0; x < w; x++) {
        const idx = row + x;
        if (mask[idx]) { dil[idx] = 1; continue; }
        for (let m = 0; m < off.length; m += 2) {
          const nx = x + off[m], ny = y + off[m + 1];
          if (nx >= 0 && nx < w && ny >= 0 && ny < h && mask[ny * w + nx]) {
            dil[idx] = 1;
            break;
          }
        }
      }
    }
    const closed = new Uint8Array(n);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      for (let x = 0; x < w; x++) {
        const idx = row + x;
        if (!dil[idx]) continue;
        let ok = 1;
        for (let m = 0; m < off.length; m += 2) {
          const nx = x + off[m], ny = y + off[m + 1];
          // Out-of-bounds stays 1 in erosion (matches OpenCV MORPH_CLOSE), keeping leaves at photo edges.
          if (nx >= 0 && nx < w && ny >= 0 && ny < h && !dil[ny * w + nx]) {
            ok = 0;
            break;
          }
        }
        closed[idx] = ok;
      }
    }

    // 3. Border flood-fill to fill interior holes (brown spots inside leaves stay inside the mask).
    const outside = new Uint8Array(n);
    const stack = new Int32Array(n);
    let top = 0;
    for (let x = 0; x < w; x++) {
      const tIdx = x, bIdx = (h - 1) * w + x;
      if (!closed[tIdx] && !outside[tIdx]) { outside[tIdx] = 1; stack[top++] = tIdx; }
      if (!closed[bIdx] && !outside[bIdx]) { outside[bIdx] = 1; stack[top++] = bIdx; }
    }
    for (let y = 1; y < h - 1; y++) {
      const lIdx = y * w, rIdx = y * w + w - 1;
      if (!closed[lIdx] && !outside[lIdx]) { outside[lIdx] = 1; stack[top++] = lIdx; }
      if (!closed[rIdx] && !outside[rIdx]) { outside[rIdx] = 1; stack[top++] = rIdx; }
    }
    while (top > 0) {
      const p = stack[--top];
      const x = p % w, y = (p / w) | 0;
      if (x > 0) { const q = p - 1; if (!closed[q] && !outside[q]) { outside[q] = 1; stack[top++] = q; } }
      if (x < w - 1) { const q = p + 1; if (!closed[q] && !outside[q]) { outside[q] = 1; stack[top++] = q; } }
      if (y > 0) { const q = p - w; if (!closed[q] && !outside[q]) { outside[q] = 1; stack[top++] = q; } }
      if (y < h - 1) { const q = p + w; if (!closed[q] && !outside[q]) { outside[q] = 1; stack[top++] = q; } }
    }

    const filled = new Uint8Array(n);
    for (let i = 0; i < n; i++) filled[i] = outside[i] ? 0 : 1;

    // 4. Connected components (4-connected): discard exterior specks smaller than 1% of the photo.
    const visited = new Uint8Array(n);
    const comp = new Int32Array(n);
    const minArea = MIN_PART * n;
    let leafCount = 0;
    for (let i = 0; i < n; i++) {
      if (!filled[i] || visited[i]) continue;
      let cLen = 0;
      top = 0;
      visited[i] = 1;
      stack[top++] = i;
      while (top > 0) {
        const p = stack[--top];
        comp[cLen++] = p;
        const x = p % w, y = (p / w) | 0;
        if (x > 0) { const q = p - 1; if (filled[q] && !visited[q]) { visited[q] = 1; stack[top++] = q; } }
        if (x < w - 1) { const q = p + 1; if (filled[q] && !visited[q]) { visited[q] = 1; stack[top++] = q; } }
        if (y > 0) { const q = p - w; if (filled[q] && !visited[q]) { visited[q] = 1; stack[top++] = q; } }
        if (y < h - 1) { const q = p + w; if (filled[q] && !visited[q]) { visited[q] = 1; stack[top++] = q; } }
      }
      if (cLen < minArea) {
        for (let j = 0; j < cLen; j++) filled[comp[j]] = 0;
      } else {
        leafCount += cLen;
      }
    }

    return { mask: filled, w, h, coverage: n ? leafCount / n : 0, method: 'colour' };
  }

  async function run(img, crop) {
    if (!img) return null;
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    if (!W || !H) return null;

    let m = cache.get(img);
    const ck = cropKey(crop);
    if (m && m.has(ck)) return m.get(ck);

    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const aspect = (c.w * W) / Math.max(1, c.h * H);
    const w = aspect >= 1 ? WORK : Math.max(1, Math.round(WORK * aspect));
    const h = aspect >= 1 ? Math.max(1, Math.round(WORK / aspect)) : WORK;
    const data = drawCrop(img, c, w, h, true).getContext('2d').getImageData(0, 0, w, h).data;
    const seg = buildMask(data, w, h);

    if (!m) cache.set(img, m = new Map());
    m.set(ck, seg);
    return seg;
  }

  // Build an alpha-only canvas from seg.mask with soft 1-px edge feathering for clean upscaling.
  function maskAlphaCanvas(seg) {
    const { mask, w, h } = seg;
    let big = false;
    for (let i = 0; i < mask.length; i++) if (mask[i] > 1) { big = true; break; }
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const ctx = c.getContext('2d');
    const im = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      for (let x = 0; x < w; x++) {
        const i = row + x;
        const v = big ? mask[i] : mask[i] * 255;
        if (!v) continue;
        // Soften boundary pixels slightly so upscaled leaf edges look smooth, not blocky.
        const edge = !big && ((x > 0 && !mask[i - 1]) || (x < w - 1 && !mask[i + 1]) ||
          (y > 0 && !mask[i - w]) || (y < h - 1 && !mask[i + w]));
        im.data[i * 4 + 3] = edge ? 195 : v;
      }
    }
    ctx.putImageData(im, 0, 0);
    return c;
  }

  function cutout(img, crop, seg, outW = 1200) {
    if (!img || !seg || !seg.mask) return null;
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    if (!W || !H) return null;
    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const outH = Math.max(1, Math.round(outW * (c.h * H) / Math.max(1, c.w * W)));
    const cv = drawCrop(img, c, outW, outH, false);
    const ctx = cv.getContext('2d');
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.globalCompositeOperation = 'destination-in';
    ctx.drawImage(maskAlphaCanvas(seg), 0, 0, outW, outH);
    ctx.globalCompositeOperation = 'destination-over';
    ctx.fillStyle = BG_COLOUR;
    ctx.fillRect(0, 0, outW, outH);
    ctx.globalCompositeOperation = 'source-over';
    return cv.toDataURL('image/jpeg', 0.88);
  }

  function clearCache() { cache = new WeakMap(); }

  return { run, cutout, clearCache };
})();
