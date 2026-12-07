// Photos screen: every photo the rover took, as a 2-column grid grouped by session (newest first).
// - A summary card on top for one session (the chosen one, or the latest).
// - Filters: All / Needs a look (leaf score under 80) / one session (picked from a bottom sheet).
// - Download button: copy new photos from the real rover. Check button: select photos to delete.
// Big lists are drawn bit by bit: a few sessions first, more when you scroll near the end, and
// each thumbnail is only made (cut out + analysed) when it comes close to the screen.
(() => {
  const LOOK_BELOW = 80;      // "Needs a look" = leaf score under this
  const FIRST_TILES = 24;     // how many tiles to draw before waiting for the user to scroll

  // ---------------------------------------------------------------- thumbnail work queue
  // Making a thumbnail analyses the picture, which takes a moment. Doing them one at a time keeps
  // scrolling smooth, and photos that are on screen jump to the front of the line.
  const done = new Set();     // photo ids whose thumbnail + score are ready
  const waiting = [];         // [{p, resolve}]
  const promises = {};        // photo id -> promise, so a photo is never worked on twice
  let busy = false;

  function prep(p, urgent) {
    if (promises[p.id] && (!Photos.thumb(p) || p.score === undefined)) {
      done.delete(p.id);
      delete promises[p.id];
    }
    if (!promises[p.id]) {
      // A photo from the live mission already has its thumbnail: no need to queue it.
      if (Photos.thumb(p) && p.score !== undefined) { done.add(p.id); promises[p.id] = Promise.resolve(p); }
      else promises[p.id] = new Promise(resolve => waiting.push({ p, resolve }));
    }
    if (urgent) {             // move it to the front
      const i = waiting.findIndex(w => w.p.id === p.id);
      if (i > 0) waiting.unshift(waiting.splice(i, 1)[0]);
    }
    work();
    return promises[p.id];
  }
  async function work() {
    if (busy) return;
    busy = true;
    while (waiting.length) {
      const { p, resolve } = waiting.shift();
      try {
        await Photos.prepare(p);
        const r = Photos.result(p);
        // Same fields analyseSession() fills in.
        if (r) {
          Object.assign(p, { score: r.score, green: r.green, yellow: r.yellow, brown: r.brown, cls: r.cls });
          if (r.ai) { p.ai = r.ai; if (typeof AI !== 'undefined' && AI.combine) p.cls = AI.combine(p.cls, r.ai); }
        }
      } catch (e) { /* picture failed to load: the tile just stays grey */ }
      done.add(p.id);
      resolve(p);
      await new Promise(r => setTimeout(r, 0));   // let the screen breathe between photos
    }
    busy = false;
  }
  // Every photo of a session ready -> analyseSession() (now instant, all cached) makes it official.
  async function prepSession(s) {
    await Promise.all(s.photos.map(p => prep(p)));
    await analyseSession(s);
    return s;
  }

  // ---------------------------------------------------------------- small helpers
  // Demo session names are English words with a translation; names the user typed stay as typed.
  const sName = s => esc(lang() === 'tr' && I18N_TR[s.name] ? I18N_TR[s.name] : s.name);
  const plural = (n, one, many) => n === 1 ? t(one) : t(many, { n });
  const clsOf = p => p.cls === 'ok' ? 'h-ok' : p.cls === 'mid' ? 'h-mid' : p.cls === 'bad' ? 'h-bad' : 'h-none';
  const needsLook = p => p.score != null && p.score < LOOK_BELOW;
  const keyOf = (sid, pid) => sid + '|' + pid;

  // ---------------------------------------------------------------- screen state
  // Kept between visits so coming back from a photo shows the same filter.
  const st = { look: false, sid: null, selecting: false, picked: new Set() };
  let root = null, body = null;
  let tileIO = null, moreIO = null;
  let queue = [];             // sessions still to draw (lazy)
  let tiles = new Map();      // key -> tile element of the current list
  let drawnTiles = 0;
  let refreshTimer = 0;
  let fetching = false;

  // Live mission: a new photo arrived -> refresh the list (keeping where the user scrolled to).
  Rover.on('photo', () => { if (root && root.isConnected) refreshSoon(); });

  function refreshSoon() {
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => { if (root && root.isConnected) { drawSummary(); drawList(true); } }, 150);
  }

  // Which sessions the list shows right now.
  function shownSessions() {
    if (st.sid) { const s = Sessions.get(st.sid); return s ? [s] : []; }
    return Sessions.all();
  }
  function summarySession() { return (st.sid && Sessions.get(st.sid)) || Sessions.latest(); }

  // ---------------------------------------------------------------- header
  function drawHeader() {
    const h = $('.hdr', root);
    if (st.selecting) {
      const n = st.picked.size;
      h.className = 'hdr sel';
      h.innerHTML = `
        <div class="ttl"><h1>${n ? t('{n} selected', { n }) : t('Select photos')}</h1>
          ${n ? '' : `<p>${t('Tap photos to select them')}</p>`}</div>
        <div class="acts">
          <button class="txtbtn" data-act="cancel">${t('Cancel')}</button>
          <button class="txtbtn danger" data-act="delete" ${n ? '' : 'disabled'}><span class="i">delete</span>${t('Delete')}</button>
        </div>`;
    } else {
      h.className = 'hdr';
      h.innerHTML = `
        <h1>${t('Photos')}</h1>
        <div class="acts">
          <button class="iconbtn${fetching ? ' busy' : ''}" data-act="fetch" aria-label="${t('Get new photos')}" title="${t('Get new photos')}">
            <span class="i">${fetching ? 'progress_activity' : 'download'}</span></button>
          <button class="iconbtn" data-act="select" aria-label="${t('Select photos')}" title="${t('Select photos')}">
            <span class="i">check_circle</span></button>
        </div>`;
    }
  }

  // ---------------------------------------------------------------- summary card
  function drawSummary() {
    const box = $('.sum', root);
    const s = summarySession();
    if (!s || !s.photos.length) { box.hidden = true; return; }
    box.hidden = false;
    const ready = s.photos.every(p => done.has(p.id) && Photos.thumb(p) && p.score !== undefined);
    const k = sessionStats(s);
    const head = k.avg != null
      ? (k.n === 1 ? t('1 photo · avg {a}', { a: k.avg }) : t('{n} photos · avg {a}', { n: k.n, a: k.avg }))
      : plural(k.n, '1 photo', '{n} photos');
    const live = s.status === 'running' && Rover.get() && Rover.state.mission && Rover.state.mission.sid === s.id;
    box.innerHTML = `
      <div class="top"><b>${sName(s)}</b><span class="num">${head}</span></div>
      ${ready || k.ok + k.mid + k.bad ? `
        <div class="stack">
          ${k.ok ? `<i style="flex:${k.ok};background:var(--leaf)"></i>` : ''}
          ${k.mid ? `<i style="flex:${k.mid};background:var(--amber)"></i>` : ''}
          ${k.bad ? `<i style="flex:${k.bad};background:var(--brown)"></i>` : ''}
          ${k.ok + k.mid + k.bad ? '' : '<i style="flex:1;background:var(--line)"></i>'}
        </div>
        <div class="keys">
          <span><i class="dot h-ok"></i>${t('{n} healthy', { n: k.ok })}</span>
          <span><i class="dot h-mid"></i>${t('{n} check', { n: k.mid })}</span>
          <span><i class="dot h-bad"></i>${t('{n} unhealthy', { n: k.bad })}</span>
        </div>` : `
        <div class="stack wait"><i style="flex:1"></i></div>
        <div class="keys mute"><span>${t('Checking photos…')}</span></div>`}
      ${live ? `<div class="live"><i class="dot"></i>${t('Running now')}</div>` : ''}`;
    if (!ready) prepSession(s).then(() => { if (root && root.isConnected && summarySession() === s) drawSummary(); });
  }

  // ---------------------------------------------------------------- filter chips
  function drawFilters() {
    const f = $('.filters', root);
    const chosen = st.sid && Sessions.get(st.sid);
    f.innerHTML = `
      <button class="chip${!st.look && !st.sid ? ' on' : ''}" data-act="all">${t('All')}</button>
      <button class="chip${st.look ? ' on' : ''}" data-act="look"><i class="dot h-mid"></i>${t('Needs a look')}</button>
      <button class="chip${chosen ? ' on' : ''}" data-act="sessions"><span class="i">calendar_today</span>
        <span class="nm">${chosen ? sName(chosen) : t('Sessions')}</span>${chosen ? '<span class="i x">close</span>' : ''}</button>`;
  }

  // ---------------------------------------------------------------- the grid
  // keep = true: redraw after new data, but keep the scroll position and at least as many tiles.
  // restore = {scroll, tiles}: coming back from a photo, put the list back where it was.
  function drawList(keep, restore) {
    const list = $('.list', root);
    const scroll = restore ? restore.scroll : body.scrollTop;
    const minTiles = restore ? restore.tiles : keep ? drawnTiles : 0;
    if (tileIO) tileIO.disconnect();
    tiles = new Map(); drawnTiles = 0;
    list.innerHTML = '';
    const sessions = shownSessions();
    const all = sessions.flatMap(s => s.photos);

    // Empty states.
    if (!all.length) {
      list.innerHTML = empty('photo_library', st.sid ? t('No photos in this session') : t('No photos yet'),
        st.sid ? '' : t('Start a mission and the rover takes a photo every few metres.'));
      queue = []; return;
    }
    if (st.look) {
      // Need every score before we know what "needs a look". Show a short wait, then draw.
      const notReady = sessions.filter(s => !s.photos.every(p => done.has(p.id) && Photos.thumb(p) && p.score !== undefined));
      if (notReady.length) {
        list.innerHTML = `<div class="wait-msg"><span class="i spin">progress_activity</span>${t('Checking photos…')}</div>`;
        Promise.all(notReady.map(prepSession)).then(() => { if (root && root.isConnected && st.look) { drawSummary(); drawList(true); } });
        queue = []; return;
      }
      if (!all.some(needsLook)) {
        list.innerHTML = empty('eco', t('Nothing needs a look'), t('Nothing needs a look. All plants look healthy.'), true);
        queue = []; return;
      }
    }

    tileIO = new IntersectionObserver(seen, { root: body, rootMargin: '400px 0px' });
    queue = sessions.slice();
    drawMore(Math.max(FIRST_TILES, minTiles));
    if (keep || restore) body.scrollTop = scroll;
    // Quietly analyse the rest in the background (after the visible ones), so scores fill in.
    sessions.forEach(s => prepSession(s));
  }

  // Draw whole sessions from the queue until about `want` tiles are on the page.
  function drawMore(want) {
    const list = $('.list', root);
    const target = drawnTiles + want;
    while (queue.length && drawnTiles < target) {
      const s = queue.shift();
      const photos = st.look ? s.photos.filter(needsLook) : s.photos;
      if (!photos.length) continue;
      const g = document.createElement('section');
      g.className = 'grp';
      g.innerHTML = `
        <div class="day"><span class="num">${fmtDay(s.start)} · ${fmtTime(s.start)}</span><span class="nm">${sName(s)}</span></div>
        <div class="grid">${photos.map(p => tileHtml(s, p)).join('')}</div>`;
      list.appendChild(g);
      $$('.ph', g).forEach(el => {
        const p = s.photos.find(q => q.id === el.dataset.pid);
        tiles.set(keyOf(s.id, p.id), el);
        el._photo = p;
        if (!(done.has(p.id) && Photos.thumb(p) && p.score !== undefined)) tileIO.observe(el);
      });
      drawnTiles += photos.length;
    }
    // A marker at the end: when it scrolls into view, draw the next sessions.
    const old = $('.more', root); if (old) old.remove();
    if (queue.length) {
      const m = document.createElement('div');
      m.className = 'more';
      list.appendChild(m);
      if (!moreIO) moreIO = new IntersectionObserver(es => {
        if (es.some(e => e.isIntersecting)) drawMore(FIRST_TILES);
      }, { root: body, rootMargin: '600px 0px' });
      moreIO.disconnect();
      moreIO.observe(m);
    }
  }

  function tileHtml(s, p) {
    const ready = done.has(p.id) && Photos.thumb(p) && p.score !== undefined;
    const picked = st.picked.has(keyOf(s.id, p.id));
    return `<button class="ph${ready ? '' : ' loading'}${picked ? ' picked' : ''}" data-sid="${esc(s.id)}" data-pid="${esc(p.id)}"
      aria-label="${t('Photo')} ${p.n}">
      ${ready ? `<img src="${Photos.thumb(p)}" alt="">` : ''}
      ${p.soil != null ? `<span class="soil num"><span class="i">water_drop</span>${pct(p.soil)}</span>` : ''}
      ${ready ? badgeHtml(p) + aiPillHtml(p) : ''}
      <span class="tick"><span class="i${picked ? ' f' : ''}">${picked ? 'check_circle' : 'radio_button_unchecked'}</span></span>
    </button>`;
  }
  function badgeHtml(p) {
    return p.score != null
      ? `<span class="badge num"><i class="dot ${clsOf(p)}"></i>${p.score}</span>`
      : `<span class="badge"><i class="dot h-none"></i>${t('No leaf')}</span>`;
  }
  function aiPillHtml(p) {
    if (typeof AI === 'undefined' || !AI.sick || !AI.sick(p.ai)) return '';
    const name = AI.label(p.ai);
    return `<span class="ai-pill" title="${esc(name)}"><span class="i">coronavirus</span><span>${esc(name)}</span></span>`;
  }

  // A tile came near the screen: make its thumbnail first, then fill it in.
  function seen(entries) {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const el = e.target, p = el._photo;
      tileIO.unobserve(el);
      prep(p, true).then(() => fill(el, p));
    });
  }
  function fill(el, p) {
    if (!el.isConnected || !el.classList.contains('loading')) return;
    const src = Photos.thumb(p);
    if (!src) return;
    el.classList.remove('loading');
    el.insertAdjacentHTML('afterbegin', `<img src="${src}" alt="">`);
    el.querySelector('.tick').insertAdjacentHTML('beforebegin', badgeHtml(p) + aiPillHtml(p));
  }

  function empty(icon, title, text, good) {
    return `<div class="empty${good ? ' good' : ''}"><span class="ic"><span class="i">${icon}</span></span>
      <b>${title}</b>${text && text !== title ? `<p>${text}</p>` : ''}</div>`;
  }

  // ---------------------------------------------------------------- actions
  async function getNewPhotos() {
    if (fetching) return;
    const rover = Rover.get();
    if (Rover.state.kind === 'demo') { App.toast(t('All photos are already on your phone'), { icon: 'check_circle', kind: 'ok' }); return; }
    if (!Rover.state.connected) { App.toast(t("Can't reach the rover"), { icon: 'wifi_off', kind: 'warn' }); return; }
    const count = () => Sessions.all().reduce((a, s) => a + s.photos.length, 0);
    const before = count();
    fetching = true; drawHeader();
    try {
      await rover.fetchPhotos();
      const n = count() - before;
      App.toast(n > 0 ? plural(n, '1 new photo', '{n} new photos') : t('No new photos'), { icon: n > 0 ? 'download_done' : 'check_circle', kind: 'ok' });
    } catch (e) {
      App.toast(t("Couldn't get photos from the rover"), { icon: 'error', kind: 'bad' });
    }
    fetching = false;
    if (root && root.isConnected) { drawHeader(); drawSummary(); drawFilters(); drawList(true); }
  }

  function chooseSession() {
    const list = Sessions.all();
    const row = (sid, title, sub, on) => `
      <button class="phs-row${on ? ' on' : ''}" data-sid="${esc(sid)}">
        <span class="ic"><span class="i">${sid ? 'calendar_today' : 'photo_library'}</span></span>
        <span class="tx"><b>${title}</b><small class="num">${sub}</small></span>
        ${on ? '<span class="i f ok">check_circle</span>' : ''}
      </button>`;
    const total = list.reduce((a, s) => a + s.photos.length, 0);
    const html = `<div class="phs-sheet">
      <h2>${t('Choose a session')}</h2>
      ${row('', t('All sessions'), plural(total, '1 photo', '{n} photos'), !st.sid)}
      ${list.map(s => {
        const k = sessionStats(s);
        const sub = fmtDay(s.start) + ' · ' + fmtTime(s.start) + ' · ' + plural(k.n, '1 photo', '{n} photos');
        return row(s.id, sName(s), sub, st.sid === s.id);
      }).join('')}
    </div>`;
    const sheet = App.sheet(html);
    sheet.addEventListener('click', e => {
      const b = e.target.closest('.phs-row'); if (!b) return;
      st.sid = b.dataset.sid || null;
      App.closeSheet();
      body.scrollTop = 0;
      drawSummary(); drawFilters(); drawList();
    });
  }

  function setSelecting(on) {
    st.selecting = on; st.picked.clear();
    root.classList.toggle('selecting', on);
    $$('.ph.picked', root).forEach(el => { el.classList.remove('picked'); markTick(el, false); });
    drawHeader();
  }
  function markTick(el, on) {
    const i = $('.tick .i', el);
    i.className = 'i' + (on ? ' f' : '');
    i.textContent = on ? 'check_circle' : 'radio_button_unchecked';
  }
  function togglePick(el) {
    const k = keyOf(el.dataset.sid, el.dataset.pid);
    const on = !st.picked.has(k);
    if (on) st.picked.add(k); else st.picked.delete(k);
    el.classList.toggle('picked', on);
    markTick(el, on);
    drawHeader();
  }
  async function deletePicked() {
    const n = st.picked.size; if (!n) return;
    const ok = await App.confirm(plural(n, 'Delete 1 photo?', 'Delete {n} photos?'),
      t("They are removed from this phone. This can't be undone."), t('Delete'), true);
    if (!ok) return;
    [...st.picked].forEach(k => { const [sid, pid] = k.split('|'); Sessions.removePhoto(sid, pid); });
    setSelecting(false);
    App.toast(plural(n, '1 photo deleted', '{n} photos deleted'), { icon: 'delete', kind: 'ok' });
    if (root && root.isConnected) { drawSummary(); drawFilters(); drawList(true); }
  }

  function onClick(e) {
    const a = e.target.closest('[data-act]');
    if (a) {
      const act = a.dataset.act;
      if (act === 'fetch') getNewPhotos();
      else if (act === 'select') setSelecting(true);
      else if (act === 'cancel') setSelecting(false);
      else if (act === 'delete') deletePicked();
      else if (act === 'all') { st.look = false; st.sid = null; body.scrollTop = 0; drawSummary(); drawFilters(); drawList(); }
      else if (act === 'look') { st.look = !st.look; body.scrollTop = 0; drawFilters(); drawList(); }
      else if (act === 'sessions') {
        // The little x on a chosen session clears it; the rest of the chip opens the list.
        if (e.target.classList.contains('x')) { st.sid = null; drawSummary(); drawFilters(); drawList(); }
        else chooseSession();
      }
      return;
    }
    const tile = e.target.closest('.ph');
    if (!tile) return;
    if (st.selecting) togglePick(tile);
    else App.go('photo', { sid: tile.dataset.sid, pid: tile.dataset.pid });
  }

  // ---------------------------------------------------------------- register
  App.screen('photos', {
    nav: 'photos',
    bars: { color: '#F4F1E8', dark: true },
    barsDark: { color: '#0E1511', dark: false },
    render(r, params) {
      root = r;
      // Coming back (Android back / rerender) with the same filter: remember the scroll position.
      const restore = st.left && !(params && params.sid !== undefined && params.sid !== st.sid) ? st.left : null;
      st.left = null;
      if (params && params.sid !== undefined) st.sid = Sessions.get(params.sid) ? params.sid : null;
      if (st.sid && !Sessions.get(st.sid)) st.sid = null;     // that session was deleted meanwhile
      st.selecting = false; st.picked.clear();
      root.innerHTML = `
        <div class="hdr"></div>
        <div class="body">
          <div class="sum"></div>
          <div class="filters"></div>
          <div class="list"></div>
        </div>`;
      body = $('.body', root);
      moreIO = null;
      root.addEventListener('click', onClick);
      drawHeader(); drawSummary(); drawFilters(); drawList(false, restore);
    },
    leave() {
      if (body) st.left = { scroll: body.scrollTop, tiles: drawnTiles };
      if (tileIO) tileIO.disconnect();
      if (moreIO) moreIO.disconnect();
      clearTimeout(refreshTimer);
      root = null;
    },
    back() {
      if (st.selecting) { setSelecting(false); return true; }
      return false;
    },
  });
})();
