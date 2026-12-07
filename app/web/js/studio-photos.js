// Studio view "All photos": every photo from every session in one grid.
// Filters (health class, session) and a sort order sit above the grid.
// Pictures are analysed one session at a time, so the grid shows up straight away
// and the thumbnails + scores fill in as each session is done ("progressive rendering").
(() => {
  // Remembered between visits, so going to a photo and coming back keeps your choice.
  const state = { filter: 'all', sort: 'new', sid: '' };
  let run = 0;          // bumps every render/leave: old async loops see it changed and stop
  let gridRun = 0;      // bumps every drawGrid/leave: cancels stale requestAnimationFrame chunks
  let main = null;

  const FILTERS = [
    { id: 'all', label: 'All' },
    { id: 'mid', label: 'Needs a look', dot: 'h-mid' },
    { id: 'ok', label: 'Healthy', dot: 'h-ok' },
    { id: 'bad', label: 'Unhealthy', dot: 'h-bad' },
    { id: 'sick', label: 'Diseases found', dot: 'h-bad' },
  ];
  const SORTS = [
    { id: 'new', label: 'Newest' },
    { id: 'score', label: 'Lowest score' },
    { id: 'dry', label: 'Driest soil' },
  ];

  // Photos that match the current filters, in the chosen order.
  function pick() {
    let list = Sessions.allPhotos();
    if (state.sid) list = list.filter(p => p.sid === state.sid);
    if (state.filter === 'sick') list = list.filter(p => typeof AI !== 'undefined' && AI.sick(p.ai));
    else if (state.filter !== 'all') list = list.filter(p => p.cls === state.filter);
    const by = {
      new: (a, b) => b.t - a.t,
      // photos without a score yet (still analysing) go to the end
      score: (a, b) => (a.score ?? 999) - (b.score ?? 999) || b.t - a.t,
      dry: (a, b) => (a.soil ?? 999) - (b.soil ?? 999) || b.t - a.t,
    }[state.sort];
    return list.sort(by);
  }

  function card(p) {
    const th = Photos.thumb(p);
    const badge = p.score != null
      ? `<span class="sv-badge num"><i class="dot h-${p.cls}"></i>${p.score}</span>` : '';
    const soil = p.soil != null
      ? `<span class="sv-soil num"><span class="i">water_drop</span>${pct(p.soil)}</span>` : '';
    const where = p.row ? ' · ' + t('Row {n}', { n: p.row }) : '';
    const aiChip = typeof AI !== 'undefined' && p.ai && (AI.sick(p.ai) || AI.sure(p.ai))
      ? `<div class="sv-ai">${AI.chipHtml(p.ai)}</div>` : '';
    return `<button class="sv-card" data-sid="${esc(p.sid)}" data-pid="${esc(p.id)}">
      <div class="sv-thumb">${th ? `<img src="${th}" alt="">` : '<span class="sv-wait"></span>'}${soil}${badge}</div>
      <div class="sv-cap"><div class="sv-cap1"><b>${esc(sessionName({ name: p.sname }))}</b><span class="num">${fmtTime(p.t)}</span></div>
        <span class="num">${t('Photo {n}', { n: p.n })}${where} · ${fmtDay(p.t)}</span>${aiChip}</div>
    </button>`;
  }

  // Draws the grid + the count in the top bar. Cheap enough to call after every session.
  function drawGrid(busy) {
    if (!main) return;
    const list = pick();
    const all = Sessions.allPhotos();
    const scored = list.filter(p => p.score != null);
    const avg = scored.length ? Math.round(scored.reduce((a, p) => a + p.score, 0) / scored.length) : null;
    let meta = t('{n} photos', { n: list.length });
    if (list.length !== all.length) meta = t('{n} of {m} photos', { n: list.length, m: all.length });
    if (avg != null) meta += ' · ' + t('avg {n}', { n: avg });
    $('.sv-count', main).textContent = meta;
    $('.sv-busy', main).hidden = !busy;

    const g = ++gridRun;
    const grid = $('.sv-grid', main);
    if (!list.length) {
      grid.innerHTML = `<div class="sv-empty"><span class="i">photo_library</span>
        <b>${t(all.length ? 'No photos match these filters' : 'No photos yet')}</b>
        <span>${t(all.length ? 'Try another filter or session.' : 'Run a mission with the rover, then get the new photos.')}</span></div>`;
      return;
    }
    // Build in chunks of 40 cards per frame, so a big history doesn't freeze the page.
    const my = run;
    grid.innerHTML = '';
    let i = 0;
    (function chunk() {
      if (my !== run || g !== gridRun || !main) return;
      grid.insertAdjacentHTML('beforeend', list.slice(i, i + 40).map(card).join(''));
      i += 40;
      if (i < list.length) requestAnimationFrame(chunk);
    })();
  }

  function render(root, params = {}) {
    main = root;
    const my = ++run;
    let busy = true;       // true while pictures are still being analysed
    if (params.sid !== undefined) state.sid = params.sid;
    if (state.sid && !Sessions.get(state.sid)) state.sid = '';
    const sessions = Sessions.all();

    root.innerHTML = `<div class="sv-view">
      <div class="top">
        <div><h1>${t('All photos')}</h1><div class="meta sv-count num"></div></div>
        <span class="sv-busy" hidden><span class="i sv-spin">progress_activity</span>${t('Checking leaves…')}</span>
        <div class="sp"></div>
        <label class="tbtn sv-sel"><span class="i">swap_vert</span>
          <select class="sv-sort" aria-label="${t('Sort')}">
            ${SORTS.map(s => `<option value="${s.id}"${s.id === state.sort ? ' selected' : ''}>${t(s.label)}</option>`).join('')}
          </select></label>
        <label class="tbtn sv-sel"><span class="i">calendar_today</span>
          <select class="sv-sess" aria-label="${t('Session')}">
            <option value="">${t('All sessions')}</option>
            ${sessions.map(s => `<option value="${esc(s.id)}"${s.id === state.sid ? ' selected' : ''}>${esc(sessionName(s))} · ${fmtDay(s.start)}</option>`).join('')}
          </select></label>
      </div>
      <div class="sv-scroll">
        <div class="sv-chips">${FILTERS.map(f => `<button class="chip${f.id === state.filter ? ' on' : ''}" data-f="${f.id}">
          ${f.dot ? `<i class="dot ${f.dot}"></i>` : ''}${t(f.label)}</button>`).join('')}</div>
        <div class="sv-grid"></div>
      </div>
    </div>`;

    $$('.sv-chips .chip', root).forEach(b => b.onclick = () => {
      state.filter = b.dataset.f;
      $$('.sv-chips .chip', root).forEach(x => x.classList.toggle('on', x === b));
      drawGrid(busy);
    });
    $('.sv-sort', root).onchange = e => { state.sort = e.target.value; drawGrid(busy); };
    $('.sv-sess', root).onchange = e => { state.sid = e.target.value; drawGrid(busy); };
    // One listener for the whole grid (cards are rebuilt often).
    $('.sv-grid', root).onclick = e => {
      const c = e.target.closest('.sv-card');
      if (c) Studio.go('sessions', { sid: c.dataset.sid, pid: c.dataset.pid });
    };

    // Show what we already have, then analyse session by session (newest first,
    // because those are the photos people usually want to see).
    drawGrid(true);
    (async () => {
      for (const s of sessions) {
        try { await analyseSession(s); } catch (err) { console.warn('analyse failed', s.id, err); }
        if (my !== run) return;            // view was left or redrawn
        drawGrid(true);
      }
      busy = false;
      if (my === run) drawGrid(false);
    })();
  }

  Studio.view('photos', {
    render,
    leave() { run++; gridRun++; main = null; },
  });
})();
