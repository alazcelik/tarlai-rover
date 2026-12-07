// FIELD screen: a map of one mission (session). Every photo is a coloured dot on the field.
// Tap a dot to see that photo's leaf health and soil; switch the map between leaf health, soil and the driven path.
// While a mission is running the map is live: new dots appear and the rover arrow moves.

(() => {
  // What the screen is showing right now. Kept outside render() so the Rover events
  // (which we can only subscribe to once) can reach the open screen.
  let cur = null;   // { root, s, mode, pid, zoom:{k,x,y}, follow, lastPos, lastDraw }

  const CLS_LABEL = { ok: 'Healthy', mid: 'Check', bad: 'Unhealthy', none: 'Not analysed' };
  const CLS_DOT = { ok: 'h-ok', mid: 'h-mid', bad: 'h-bad', none: '' };

  // Seed session names ("Tomato rows") are in the dictionary; names the user typed are not,
  // so show those as they are (and don't report them as "missing Turkish").
  const nameOf = s => (lang() === 'tr' && I18N_TR[s.name]) ? I18N_TR[s.name] : s.name;

  // Is this session the mission the rover is doing right now?
  function isLive(s) {
    const m = Rover.get() && Rover.state.mission;
    return !!(m && s && m.sid === s.id && m.state !== 'done');
  }

  // The session to show when none was asked for: the running mission, else the newest one.
  function defaultSession() {
    const m = Rover.get() && Rover.state.mission;
    if (m && m.state !== 'done' && Sessions.get(m.sid)) return Sessions.get(m.sid);
    return Sessions.latest();
  }

  function subtitle(s) {
    const end = s.end || Date.now();      // a running mission has no end yet
    return `${fmtDay(s.start)} · ${fmtMin(end - s.start)} · ${t('{m} m driven', { m: Math.round(s.dist || 0) })}`;
  }

  // ---------------------------------------------------------------- page skeleton
  function render(root, params = {}) {
    const s = (params.sid && Sessions.get(params.sid)) || defaultSession();
    cur = { root, s, mode: 'leaf', pid: params.pid || null, zoom: { k: 1, x: 0, y: 0 }, follow: false, lastPos: null, lastDraw: 0 };

    if (!s) {   // no missions at all yet
      root.innerHTML = `<div class="f-body">
        ${header(null)}
        <div class="f-empty f-empty-page">
          <span class="i">map</span>
          <h2>${t('No missions yet')}</h2>
          <p>${t('Start a mission and the photos will show up here on a map of the field.')}</p>
        </div></div>`;
      $('.f-back', root).onclick = () => App.back();
      return;
    }

    // .f-body scrolls on short phones; the shell adds the bottom nav bar after it.
    root.innerHTML = `<div class="f-body">
      ${header(s)}
      <div class="seg" role="tablist">
        <a role="tab" data-mode="leaf"><span class="i">eco</span>${t('Leaf health')}</a>
        <a role="tab" data-mode="soil"><span class="i">water_drop</span>${t('Soil')}</a>
        <a role="tab" data-mode="path"><span class="i">route</span>${t('Path')}</a>
      </div>
      <div class="f-map">
        <div class="f-zoom"></div>
        <div class="legend"></div>
        <button class="fab f-loc" aria-label="${t('Re-centre map')}"><span class="i">my_location</span></button>
        <button class="fab f-layers" aria-label="${t('Other sessions')}"><span class="i">layers</span></button>
      </div>
      <div class="f-sheet"></div></div>`;

    $('.f-back', root).onclick = () => App.back();
    $('.f-share', root).onclick = () => share(cur.s);
    $$('.seg a', root).forEach(a => a.onclick = () => { cur.mode = a.dataset.mode; drawAll(); });
    $('.f-loc', root).onclick = recentre;
    $('.f-layers', root).onclick = pickSession;
    setupMap($('.f-map', root));

    // Scores and colour splits are worked out from the pictures; that takes a moment the first time.
    $('.f-zoom', root).innerHTML = `<div class="f-wait"><span class="i">hourglass_top</span></div>`;
    analyseSession(s).then(() => { if (cur && cur.root === root) drawAll(); });
  }

  function header(s) {
    return `
      <div class="hdr">
        <button class="iconbtn f-back" aria-label="${t('Back')}"><span class="i">arrow_back</span></button>
        <div class="t">
          <h1>${s ? esc(nameOf(s)) : t('Field')}</h1>
          ${s ? `<p class="f-sub">${esc(subtitle(s))}</p>` : ''}
        </div>
        ${s ? `<button class="iconbtn f-share" aria-label="${t('Share')}"><span class="i">ios_share</span></button>` : ''}
      </div>`;
  }

  function drawAll() {
    if (!cur) return;
    const r = cur.root;
    $$('.seg a', r).forEach(a => a.classList.toggle('on', a.dataset.mode === cur.mode));
    $('.seg', r).style.display = cur.s.noMap ? 'none' : '';
    $('.f-sub', r).textContent = subtitle(cur.s);
    drawLegend();
    drawMap();
    drawSheet();
  }

  // ---------------------------------------------------------------- legend
  function drawLegend() {
    const el = $('.legend', cur.root);
    if (cur.s.noMap) { el.innerHTML = ''; return; }
    if (cur.mode === 'leaf') el.innerHTML =
      `<span><i class="dot h-ok"></i>${t('Healthy')}</span><span><i class="dot h-mid"></i>${t('Check')}</span><span><i class="dot h-bad"></i>${t('Unhealthy')}</span>`;
    else if (cur.mode === 'soil') el.innerHTML =
      `<span>${t('Dry')}<i class="f-grad"></i>${t('Wet')}</span>`;
    else el.innerHTML =
      `<span><i class="f-start"></i>${t('Start')}</span><span><i class="f-line"></i>${t('Driven')}</span>` +
      (isLive(cur.s) ? `<span><i class="f-rov"><span class="i f">navigation</span></i>${t('Rover')}</span>` : '');
  }

  // ---------------------------------------------------------------- the map
  function drawMap() {
    const box = $('.f-zoom', cur.root);
    const s = cur.s;
    $('.f-map', cur.root).classList.toggle('nomap', !!s.noMap);
    if (s.noMap) {   // real-rover photos without positions: no map, but still show the photos
      box.innerHTML = `
        <div class="f-empty">
          <span class="i">location_off</span>
          <h2>${t('No map for these photos')}</h2>
          <p>${t('The rover did not know where it was, so these photos can\'t be put on the field.')}</p>
          <div class="f-grid">${s.photos.map(p => `
            <button class="f-tile ${p.id === cur.pid ? 'on' : ''}" data-pid="${esc(p.id)}">
              <img src="${Photos.thumb(p)}" alt=""><i class="dot ${CLS_DOT[p.cls || 'none']}"></i></button>`).join('')}</div>
          <button class="btn ghost f-allph"><span class="i">photo_library</span>${t('See all photos')}</button>
        </div>`;
      $('.f-allph', box).onclick = () => App.go('photos', { sid: s.id });
      return;
    }
    const live = isLive(s);
    box.innerHTML = FieldMap.svg(s, { orient: 'portrait', mode: cur.mode, selected: cur.pid, live });
    cur.lastDraw = Date.now();
    if (live) cur.lastPos = { ...Rover.state.pos };
    applyZoom();
  }

  // ---------------------------------------------------------------- bottom sheet
  function drawSheet() {
    const el = $('.f-sheet', cur.root);
    const s = cur.s;
    const p = cur.pid && s.photos.find(q => q.id === cur.pid);
    if (!p) cur.pid = null;
    // The Path view has no dots, so it shows the summary (the chosen photo comes back in the other views).
    if (!p || cur.mode === 'path') { el.innerHTML = summaryHtml(s); return; }

    const cls = p.cls || 'none';
    const g = p.green ?? 0, y = p.yellow ?? 0, b = p.brown ?? 0;
    el.innerHTML = `
      <div class="grab"></div>
      <div class="row">
        <button class="ph f-open" aria-label="${t('Open photo')}"><img src="${Photos.thumb(p)}" alt=""></button>
        <div class="f-info">
          <h3><span class="dot ${CLS_DOT[cls]}"></span>${t('Photo {n} · {c}', { n: p.n, c: t(CLS_LABEL[cls]) })}</h3>
          <div class="score"><b class="num">${p.score ?? '—'}</b><span>${t('/ 100 leaf health')}</span></div>
          ${typeof AI !== 'undefined' && p.ai ? `<div class="f-ai">${AI.chipHtml(p.ai)}</div>` : ''}
          <div class="meta">
            <span><span class="i">water_drop</span><span class="num">${pct(p.soil)}</span></span>
            <span><span class="i">schedule</span>${fmtTime(p.t)}</span>
            ${p.row ? `<span><span class="i">straighten</span>${t('Row {n}', { n: p.row })}</span>` : ''}
          </div>
        </div>
        <button class="f-x" aria-label="${t('Close')}"><span class="i">close</span></button>
      </div>
      <div class="mix"><i style="flex:${g};background:var(--leaf)"></i><i style="flex:${y};background:var(--amber)"></i><i style="flex:${b};background:var(--brown)"></i></div>
      <div class="mixl"><span>${t('Green {pct}', { pct: g })}</span><span>${t('Yellow {pct}', { pct: y })}</span><span>${t('Brown {pct}', { pct: b })}</span></div>
      ${p.note ? `<p class="f-note"><span class="i">sticky_note_2</span><span>${esc(p.note)}</span></p>` : ''}
      <div class="acts">
        <button class="btn ghost f-note-btn"><span class="i">edit_note</span>${p.note ? t('Edit note') : t('Add note')}</button>
        <button class="btn dark f-open"><span class="i">open_in_full</span>${t('Open photo')}</button>
      </div>`;
    $$('.f-open', el).forEach(bt => bt.onclick = () => App.go('photo', { sid: s.id, pid: p.id }));
    $('.f-x', el).onclick = () => select(null);
    $('.f-note-btn', el).onclick = async () => {
      const v = await App.prompt(t('Note for photo {n}', { n: p.n }), p.note || '', t('Save'));
      if (v == null || !cur || cur.s !== s) return;
      p.note = v.trim();
      Sessions.update(s);
      drawSheet();
      App.toast(p.note ? t('Note saved') : t('Note removed'), { icon: 'edit_note', kind: 'ok' });
    };
  }

  function summaryHtml(s) {
    const st = sessionStats(s);
    const tot = st.ok + st.mid + st.bad;
    const dis = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(s.photos) : [];
    const hint = s.noMap ? t('Tap a photo to see it') : t('Tap a dot to see the photo');
    return `
      <div class="grab"></div>
      <div class="f-sum">
        <div class="f-sumtop">
          <h3>${st.avg != null ? t('{n} photos · avg {a}', { n: st.n, a: st.avg }) : t('{n} photos', { n: st.n })}</h3>
          ${isLive(s) ? `<span class="f-live"><i></i>${t('Live')}</span>` : ''}
        </div>
        ${tot ? `
          <div class="mix"><i style="flex:${st.ok};background:var(--leaf)"></i><i style="flex:${st.mid};background:var(--amber)"></i><i style="flex:${st.bad};background:var(--brown)"></i></div>
          <div class="mixl"><span><i class="dot h-ok"></i>${t('{n} healthy', { n: st.ok })}</span><span><i class="dot h-mid"></i>${t('{n} check', { n: st.mid })}</span><span><i class="dot h-bad"></i>${t('{n} unhealthy', { n: st.bad })}</span></div>` : ''}
        ${dis.length ? `
          <div class="ai-dis f-dis">
            <span class="ai-dis-lab">${esc(t('Diseases found'))}</span>
            <div class="ai-dis-chips">${dis.map(d => `<span class="ai-chip sick"><span class="i">coronavirus</span><span class="ai-n">${esc(d.label)}</span><b class="num">×${d.count}</b></span>`).join('')}</div>
          </div>` : ''}
        ${st.driest ? `<p class="f-dry"><span class="i">water_drop</span>${t('Driest spot: photo {n}, {soil}', { n: st.driest.n, soil: st.driest.soil })}${st.driest.row ? ' · ' + t('Row {n}', { n: st.driest.row }) : ''}</p>` : ''}
        <p class="f-hint"><span class="i">touch_app</span>${st.n ? hint : t('No photos yet')}</p>
      </div>`;
  }

  // Select a photo (or null to go back to the summary).
  function select(pid) {
    cur.pid = pid;
    if (cur.s.noMap) $$('.f-tile', cur.root).forEach(b => b.classList.toggle('on', b.dataset.pid === pid));
    else drawMap();
    drawSheet();
  }

  // ---------------------------------------------------------------- zoom + pan + taps
  // The map sits in a wrapper we move with a CSS transform: one finger drags, two fingers pinch.
  // A touch that barely moves counts as a tap (select the dot under it, or close the photo).
  function setupMap(map) {
    const pts = new Map();
    let start = null, moved = false, downTarget = null;

    map.addEventListener('pointerdown', e => {
      if (e.target.closest('.fab,.legend,.f-empty')) return;
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      try { map.setPointerCapture(e.pointerId); } catch (_) {}
      start = snapshot(); moved = false;
      if (pts.size === 1) downTarget = e.target;   // pointer capture hides the real target later
    });
    map.addEventListener('pointermove', e => {
      if (!pts.has(e.pointerId) || !start) return;
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const now = snapshot();
      if (Math.hypot(now.cx - start.cx, now.cy - start.cy) > 8 || Math.abs(now.dist - start.dist) > 8) moved = true;
      if (!moved) return;
      const z = cur.zoom, r = map.getBoundingClientRect();
      const k = clamp(start.k * (start.dist ? now.dist / start.dist : 1), 1, 4);
      // keep the point under the fingers' centre still while zooming
      const ox = start.cx - r.left, oy = start.cy - r.top;
      z.x = (now.cx - r.left) - (ox - start.x) * k / start.k;
      z.y = (now.cy - r.top) - (oy - start.y) * k / start.k;
      z.k = k;
      cur.follow = false; $('.f-loc', cur.root).classList.remove('on');
      applyZoom();
    });
    const up = e => {
      if (!pts.has(e.pointerId)) return;
      pts.delete(e.pointerId);
      if (pts.size === 0) {
        if (!moved && e.type === 'pointerup') tap(downTarget);
        start = null;
      } else start = snapshot();   // one finger lifted: carry on from here
    };
    map.addEventListener('pointerup', up);
    map.addEventListener('pointercancel', up);
    // Mouse wheel zoom, handy on the computer.
    map.addEventListener('wheel', e => {
      e.preventDefault();
      const z = cur.zoom, r = map.getBoundingClientRect();
      const k = clamp(z.k * (e.deltaY < 0 ? 1.15 : 1 / 1.15), 1, 4);
      const ox = e.clientX - r.left, oy = e.clientY - r.top;
      z.x = ox - (ox - z.x) * k / z.k; z.y = oy - (oy - z.y) * k / z.k; z.k = k;
      applyZoom();
    }, { passive: false });
    // noMap grid: plain clicks
    map.addEventListener('click', e => {
      const tile = e.target.closest('.f-tile');
      if (tile) select(tile.dataset.pid === cur.pid ? null : tile.dataset.pid);
    });

    function snapshot() {
      const a = [...pts.values()];
      const cx = a.reduce((s, p) => s + p.x, 0) / a.length, cy = a.reduce((s, p) => s + p.y, 0) / a.length;
      const dist = a.length > 1 ? Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y) : 0;
      return { cx, cy, dist, k: cur.zoom.k, x: cur.zoom.x, y: cur.zoom.y };
    }
  }

  function tap(target) {
    if (!cur || cur.s.noMap) return;
    // Look for the pin under the finger (event delegation on [data-pid]).
    const pin = target.closest && target.closest('[data-pid]');
    if (pin) select(pin.dataset.pid === cur.pid ? null : pin.dataset.pid);
    else if (cur.pid) select(null);    // tapped empty map: close the photo
  }

  // Keep the zoomed map from being dragged off screen, then apply it.
  function applyZoom() {
    const map = $('.f-map', cur.root), box = $('.f-zoom', cur.root);
    if (!map || !box) return;
    const z = cur.zoom, w = map.clientWidth, h = map.clientHeight;
    if (z.k <= 1) { z.k = 1; z.x = 0; z.y = 0; }
    z.x = clamp(z.x, w - w * z.k, 0);
    z.y = clamp(z.y, h - h * z.k, 0);
    box.style.transform = `translate(${z.x}px,${z.y}px) scale(${z.k})`;
  }

  // Centre the zoomed map on the rover arrow (when following a live mission).
  function centreOnRover() {
    const map = $('.f-map', cur.root), box = $('.f-zoom', cur.root);
    const rov = box && (box.querySelector('.rover') || box.querySelector('[data-rover]'));
    if (!rov) return;
    const z = cur.zoom, mr = map.getBoundingClientRect(), rr = rov.getBoundingClientRect();
    // rover centre in un-zoomed wrapper coordinates
    const ux = (rr.left + rr.width / 2 - mr.left - z.x) / z.k, uy = (rr.top + rr.height / 2 - mr.top - z.y) / z.k;
    z.x = map.clientWidth / 2 - ux * z.k;
    z.y = map.clientHeight / 2 - uy * z.k;
    applyZoom();
  }

  function recentre() {
    const btn = $('.f-loc', cur.root);
    if (isLive(cur.s) && !cur.follow) {
      cur.follow = true; btn.classList.add('on');
      cur.zoom.k = 2; centreOnRover();
      App.toast(t('Following the rover'), { icon: 'my_location' });
    } else {
      cur.follow = false; btn.classList.remove('on');
      cur.zoom = { k: 1, x: 0, y: 0 }; applyZoom();
    }
  }

  // ---------------------------------------------------------------- other sessions (layers button)
  function pickSession() {
    const sh = App.sheet(sessionListHtml());
    sh.classList.add('scr-field-sheet');
    sh.addEventListener('click', e => {
      const row = e.target.closest('[data-sid]');
      if (!row) return;
      App.closeSheet();
      if (row.dataset.sid !== cur.s.id) App.replace('field', { sid: row.dataset.sid });
    });
    // Older sessions may not have their leaf scores worked out yet: do that, then fill in the numbers.
    (async () => {
      for (const s of Sessions.all()) if (s.photos.some(p => p.score == null)) await analyseSession(s);
      if (sh.isConnected) sh.innerHTML = sessionListHtml();
    })();
  }

  function sessionListHtml() {
    const list = Sessions.all();
    return `
      <div class="f-pick">
        <h2>${t('Sessions')}</h2>
        ${list.map(s => {
          const st = sessionStats(s);
          return `
          <button class="f-pickrow ${s.id === cur.s.id ? 'on' : ''}" data-sid="${esc(s.id)}">
            <span class="f-pickic"><span class="i">${s.noMap ? 'photo_library' : 'map'}</span></span>
            <span class="f-picktx">
              <b>${esc(nameOf(s))}${isLive(s) ? ` <em class="f-live"><i></i>${t('Live')}</em>` : ''}</b>
              <small>${fmtDay(s.start)} · ${t('{n} photos', { n: st.n })}${st.avg != null ? ' · ' + t('avg {a}', { a: st.avg }) : ''}</small>
            </span>
            ${st.ok + st.mid + st.bad ? `<span class="f-pickst">
              <span><i class="dot h-ok"></i>${st.ok}</span><span><i class="dot h-mid"></i>${st.mid}</span><span><i class="dot h-bad"></i>${st.bad}</span>
            </span>` : ''}
            ${s.id === cur.s.id ? '<span class="i f f-check">check_circle</span>' : ''}
          </button>`;
        }).join('')}
      </div>`;
  }

  // ---------------------------------------------------------------- share a text summary
  function summaryText(s) {
    const st = sessionStats(s);
    const lines = [
      `tarlAI · ${nameOf(s)}`,
      subtitle(s),
      st.avg != null ? t('{n} photos · avg leaf health {a}/100', { n: st.n, a: st.avg }) : t('{n} photos', { n: st.n }),
      t('{a} healthy · {b} check · {c} unhealthy', { a: st.ok, b: st.mid, c: st.bad }),
    ];
    if (st.driest) lines.push(t('Driest spot: photo {n}, {soil}', { n: st.driest.n, soil: st.driest.soil }) + (st.driest.row ? ' · ' + t('Row {n}', { n: st.driest.row }) : ''));
    const bad = s.photos.filter(p => p.cls === 'bad').map(p => p.n);
    if (bad.length) lines.push(t('Unhealthy: photo {list}', { list: bad.join(', ') }));
    if (typeof AI !== 'undefined' && AI.diseaseCounts) {
      const dis = AI.diseaseCounts(s.photos);
      if (dis.length) lines.push(t('Diseases found') + ': ' + dis.map(d => `${d.label} (${d.count})`).join(', '));
    }
    return lines.join('\n');
  }

  async function share(s) {
    const text = summaryText(s);
    if (App.android && App.android.share) { App.android.share(text); return; }
    if (navigator.share) {
      try { await navigator.share({ title: 'tarlAI', text }); return; }
      catch (e) { if (e && e.name === 'AbortError') return; }   // user closed the share menu
    }
    try { await navigator.clipboard.writeText(text); App.toast(t('Summary copied'), { icon: 'content_copy', kind: 'ok' }); }
    catch (_) { App.toast(t('Could not share'), { icon: 'error', kind: 'warn' }); }
  }

  // ---------------------------------------------------------------- live mission
  // Subscribed once; only acts while the field screen shows the running session.
  function visible() { return cur && cur.root && cur.root.isConnected; }
  Rover.on('photo', ({ session }) => {
    if (!visible() || !session || session.id !== cur.s.id) return;
    cur.s = session;
    drawAll();
    if (cur.follow) centreOnRover();
  });
  Rover.on('mission', () => { if (visible() && cur.s) drawAll(); });

  // Called ~5x a second: move the rover arrow (redraw at most ~3x a second, only if it moved).
  function update(state) {
    if (!visible() || !cur.s || cur.s.noMap || !isLive(cur.s)) return;
    const p = state.pos, l = cur.lastPos;
    if (l && Math.hypot(p.x - l.x, p.y - l.y) < 0.03 && p.heading === l.heading) return;
    if (Date.now() - cur.lastDraw < 300) return;
    drawMap();
    $('.f-sub', cur.root).textContent = subtitle(cur.s);
    if (cur.follow) centreOnRover();
  }

  App.screen('field', {
    nav: 'field',
    bars: { color: '#F4F1E8', dark: true },
    barsDark: { color: '#0E1511', dark: false },
    render,
    update,
    leave() { cur = null; },
    // Android back: close the open photo first, then leave normally.
    back() {
      if (cur && cur.pid) { select(null); return true; }
      return false;
    },
  });
})();
