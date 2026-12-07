// Leaf health check, the same idea as desktop/leaf_health.py but in the browser.
// It is a colour estimate, NOT a disease diagnosis.
//
//  1. Shrink the photo (speed) and find "plant coloured" pixels.
//  2. Keep the biggest blob of them and fill its holes, so brown spots inside a leaf count.
//  3. Sort the blob's pixels into green / yellow / brown and turn that into a score.
// Thresholds are copied from desktop/analysis_config.py (OpenCV hue = degrees / 2).
const Leaf = (() => {
  const C = {
    WORK: 200,                  // longest side in pixels while analysing
    LEAF_HUE_MIN: 10, LEAF_HUE_MAX: 90, LEAF_SAT_MIN: 40, LEAF_VAL_MIN: 40,
    MIN_LEAF_FRACTION: 0.03,
    GREEN_HUE_MIN: 35, GREEN_HUE_MAX: 90, YELLOW_HUE_MIN: 22, YELLOW_HUE_MAX: 35,
    CLASS_SAT_MIN: 50, DARK_VAL: 60,
    YELLOW_WEIGHT: 1.0, BROWN_WEIGHT: 2.0,
    HEALTHY_MIN: 80, CHECK_MIN: 55,
  };
  // "Field" mode is for the rover's wide photos (several plants + soil + sunlight), where the
  // close-up method above would count the soil as one big brown leaf. Here every strongly
  // coloured pixel is judged on its own, sunlit yellow-green still counts as green, and only
  // strongly saturated orange-brown counts as brown (bare soil is much greyer).
  const F = {
    SAT_MIN: 55, VAL_MIN: 45,
    GREEN_HUE_MIN: 28, GREEN_HUE_MAX: 90, YELLOW_HUE_MIN: 19, BROWN_HUE_MIN: 8, BROWN_SAT_MIN: 110,
  };

  // RGB 0-255 -> OpenCV style HSV (h 0-179, s 0-255, v 0-255)
  function hsv(r, g, b) {
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
    let h = 0;
    if (d) {
      if (max === r) h = ((g - b) / d) % 6;
      else if (max === g) h = (b - r) / d + 2;
      else h = (r - g) / d + 4;
      h *= 30; if (h < 0) h += 180;
    }
    return [h, max ? (d / max) * 255 : 0, max];
  }

  // Draw the part of `img` described by crop {x,y,w,h} (fractions 0-1) into a canvas of size w x h.
  function draw(img, crop, w, h) {
    const cv = document.createElement('canvas');
    cv.width = w; cv.height = h;
    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    cv.getContext('2d').drawImage(img, c.x * W, c.y * H, c.w * W, c.h * H, 0, 0, w, h);
    return cv;
  }

  // Biggest connected blob of `mask` (4-neighbours), with its holes filled.
  function biggestBlob(mask, w, h) {
    const label = new Int32Array(w * h).fill(-1);
    let best = -1, bestSize = 0, id = 0;
    const stack = [];
    for (let i = 0; i < w * h; i++) {
      if (!mask[i] || label[i] >= 0) continue;
      let size = 0; stack.push(i); label[i] = id;
      while (stack.length) {
        const p = stack.pop(); size++;
        const x = p % w, y = (p / w) | 0;
        if (x > 0 && mask[p - 1] && label[p - 1] < 0) { label[p - 1] = id; stack.push(p - 1); }
        if (x < w - 1 && mask[p + 1] && label[p + 1] < 0) { label[p + 1] = id; stack.push(p + 1); }
        if (y > 0 && mask[p - w] && label[p - w] < 0) { label[p - w] = id; stack.push(p - w); }
        if (y < h - 1 && mask[p + w] && label[p + w] < 0) { label[p + w] = id; stack.push(p + w); }
      }
      if (size > bestSize) { bestSize = size; best = id; }
      id++;
    }
    if (best < 0) return null;
    // Fill holes: flood the outside from the border; whatever is not reached is inside the blob.
    const outside = new Uint8Array(w * h);
    for (let x = 0; x < w; x++) { stack.push(x, (h - 1) * w + x); }
    for (let y = 0; y < h; y++) { stack.push(y * w, y * w + w - 1); }
    while (stack.length) {
      const p = stack.pop();
      if (outside[p] || label[p] === best) continue;
      outside[p] = 1;
      const x = p % w, y = (p / w) | 0;
      if (x > 0) stack.push(p - 1); if (x < w - 1) stack.push(p + 1);
      if (y > 0) stack.push(p - w); if (y < h - 1) stack.push(p + w);
    }
    const blob = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) blob[i] = outside[i] ? 0 : 1;
    return { blob, size: bestSize };
  }

  // Bilinear sample of seg.mask (0/1 or 0-255) mapped onto the w x h analysis grid.
  function sampleMask(seg, x, y, w, h, scale) {
    const sw = seg.w, sh = seg.h, m = seg.mask;
    const gx = Math.max(0, Math.min(sw - 1, (x + 0.5) * sw / w - 0.5));
    const gy = Math.max(0, Math.min(sh - 1, (y + 0.5) * sh / h - 0.5));
    const x0 = Math.floor(gx), y0 = Math.floor(gy);
    const x1 = Math.min(sw - 1, x0 + 1), y1 = Math.min(sh - 1, y0 + 1);
    const fx = gx - x0, fy = gy - y0;
    const v00 = m[y0 * sw + x0], v10 = m[y0 * sw + x1];
    const v01 = m[y1 * sw + x0], v11 = m[y1 * sw + x1];
    const v = (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy;
    return v / scale >= 0.5;
  }

  function scoreSplit(g, y, br, classes, w, h) {
    const judged = Math.max(1, g + y + br);
    const green = Math.round(100 * g / judged), yellow = Math.round(100 * y / judged);
    const brown = Math.max(0, 100 - green - yellow);
    let score = 100 - C.YELLOW_WEIGHT * (100 * y / judged) - C.BROWN_WEIGHT * (100 * br / judged);
    score = Math.round(Math.max(0, Math.min(100, score)));
    return { found: true, green, yellow, brown, score, cls: classOf(score), classes, w, h };
  }

  // Returns {found, green, yellow, brown, score, cls, classes (Uint8Array, 0 none 1 green 2 yellow 3 brown), w, h}
  function analyse(img, crop, mode, seg) {
    if (seg && seg.mask) {
      const c = crop || { x: 0, y: 0, w: 1, h: 1 };
      const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
      const aspect = (c.w * W) / Math.max(1, c.h * H);
      const w = aspect >= 1 ? C.WORK : Math.max(1, Math.round(C.WORK * aspect));
      const h = aspect >= 1 ? Math.max(1, Math.round(C.WORK / aspect)) : C.WORK;
      const classes = new Uint8Array(w * h);
      let scale = 1, cov = seg.coverage;
      for (let i = 0; i < seg.mask.length; i++) if (seg.mask[i] > 1) { scale = 255; break; }
      if (cov == null) {
        let sum = 0;
        for (let i = 0; i < seg.mask.length; i++) sum += seg.mask[i] / scale;
        cov = seg.mask.length ? sum / seg.mask.length : 0;
      }
      if (cov < C.MIN_LEAF_FRACTION) {
        return { found: false, green: 0, yellow: 0, brown: 0, score: null, cls: 'none', classes, w, h };
      }
      const data = draw(img, c, w, h).getContext('2d').getImageData(0, 0, w, h).data;
      let g = 0, yl = 0, br = 0;
      for (let py = 0; py < h; py++) {
        for (let px = 0; px < w; px++) {
          if (!sampleMask(seg, px, py, w, h, scale)) continue;
          const i = py * w + px;
          const [hh, ss, vv] = hsv(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
          if (vv < C.DARK_VAL) { br++; classes[i] = 3; continue; }      // dark = dead tissue
          if (ss < C.CLASS_SAT_MIN) continue;                           // too grey to judge
          if (hh >= C.GREEN_HUE_MIN && hh <= C.GREEN_HUE_MAX) { g++; classes[i] = 1; }
          else if (hh >= C.YELLOW_HUE_MIN && hh <= C.YELLOW_HUE_MAX) { yl++; classes[i] = 2; }
          else { br++; classes[i] = 3; }
        }
      }
      if (g + yl + br === 0) {
        return { found: false, green: 0, yellow: 0, brown: 0, score: null, cls: 'none', classes, w, h };
      }
      return scoreSplit(g, yl, br, classes, w, h);
    }

    if (mode === 'field') return analyseField(img, crop);
    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
    const aspect = (c.w * W) / Math.max(1, c.h * H);
    const w = aspect >= 1 ? C.WORK : Math.max(1, Math.round(C.WORK * aspect));
    const h = aspect >= 1 ? Math.max(1, Math.round(C.WORK / aspect)) : C.WORK;
    const data = draw(img, c, w, h).getContext('2d').getImageData(0, 0, w, h).data;
    const H_arr = new Float32Array(w * h), S_arr = new Float32Array(w * h), V_arr = new Float32Array(w * h);
    const plant = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) {
      const [hh, ss, vv] = hsv(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
      H_arr[i] = hh; S_arr[i] = ss; V_arr[i] = vv;
      plant[i] = hh >= C.LEAF_HUE_MIN && hh <= C.LEAF_HUE_MAX && ss >= C.LEAF_SAT_MIN && vv >= C.LEAF_VAL_MIN ? 1 : 0;
    }
    const b = biggestBlob(plant, w, h);
    const classes = new Uint8Array(w * h);
    if (!b || b.size < C.MIN_LEAF_FRACTION * w * h) {
      return { found: false, green: 0, yellow: 0, brown: 0, score: null, cls: 'none', classes, w, h };
    }
    let g = 0, y = 0, br = 0;
    for (let i = 0; i < w * h; i++) {
      if (!b.blob[i]) continue;
      if (V_arr[i] < C.DARK_VAL) { br++; classes[i] = 3; continue; }      // dark = dead tissue
      if (S_arr[i] < C.CLASS_SAT_MIN) continue;                           // too grey to judge
      if (H_arr[i] >= C.GREEN_HUE_MIN && H_arr[i] <= C.GREEN_HUE_MAX) { g++; classes[i] = 1; }
      else if (H_arr[i] >= C.YELLOW_HUE_MIN && H_arr[i] <= C.YELLOW_HUE_MAX) { y++; classes[i] = 2; }
      else { br++; classes[i] = 3; }
    }
    return scoreSplit(g, y, br, classes, w, h);
  }

  function analyseField(img, crop) {
    const c = crop || { x: 0, y: 0, w: 1, h: 1 };
    const aspect = (c.w * img.naturalWidth) / (c.h * img.naturalHeight);
    const w = C.WORK, h = Math.round(C.WORK / aspect);
    const data = draw(img, c, w, h).getContext('2d').getImageData(0, 0, w, h).data;
    const classes = new Uint8Array(w * h);
    let g = 0, y = 0, br = 0;
    for (let i = 0; i < w * h; i++) {
      const [hh, ss, vv] = hsv(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
      if (ss < F.SAT_MIN || vv < F.VAL_MIN) continue;
      if (hh >= F.GREEN_HUE_MIN && hh <= F.GREEN_HUE_MAX) { g++; classes[i] = 1; }
      else if (hh >= F.YELLOW_HUE_MIN && hh < F.GREEN_HUE_MIN) { y++; classes[i] = 2; }
      else if (hh >= F.BROWN_HUE_MIN && hh < F.YELLOW_HUE_MIN && ss > F.BROWN_SAT_MIN) { br++; classes[i] = 3; }
    }
    if (g + y + br < C.MIN_LEAF_FRACTION * w * h) {
      return { found: false, green: 0, yellow: 0, brown: 0, score: null, cls: 'none', classes, w, h };
    }
    const judged = g + y + br;
    const green = Math.round(100 * g / judged), yellow = Math.round(100 * y / judged);
    const brown = Math.max(0, 100 - green - yellow);
    let score = 100 - C.YELLOW_WEIGHT * (100 * y / judged) - C.BROWN_WEIGHT * (100 * br / judged);
    score = Math.round(Math.max(0, Math.min(100, score)));
    return { found: true, green, yellow, brown, score, cls: classOf(score), classes, w, h };
  }

  function classOf(score) {
    if (score == null) return 'none';
    return score >= C.HEALTHY_MIN ? 'ok' : score >= C.CHECK_MIN ? 'mid' : 'bad';
  }

  // Picture of the result: the photo darkened, with leaf pixels painted green / yellow / brown.
  function colourMap(img, crop, result, outW) {
    const cw = result.w, ch = result.h;
    const outH = Math.round(outW * ch / cw);
    const cv = draw(img, crop, outW, outH);
    const ctx = cv.getContext('2d');
    ctx.fillStyle = 'rgba(10,18,12,.55)'; ctx.fillRect(0, 0, outW, outH);
    const small = document.createElement('canvas'); small.width = cw; small.height = ch;
    const sctx = small.getContext('2d'), im = sctx.createImageData(cw, ch);
    const col = { 1: [76, 154, 42], 2: [217, 154, 30], 3: [160, 88, 42] };
    for (let i = 0; i < cw * ch; i++) {
      const k = result.classes[i]; if (!k) continue;
      im.data.set([...col[k], 235], i * 4);
    }
    sctx.putImageData(im, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(small, 0, 0, outW, outH);
    return cv;
  }

  return { analyse, colourMap, draw, classOf, C };
})();
