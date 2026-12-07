// Studio view "Sessions": one mission at a time. Summary numbers, the field map, a table of every photo
// and, on the right, the selected photo in detail (photo / compare / colour map, score, notes).
// Matches mock/desktop.html.
(() => {
  // Remembered between visits (and kept when the language changes).
  const ui = { sid: null, pid: null, map: 'leaf', img: 'compare', split: 50 };
  let root = null, s = null, run = 0, offs = [], lastMapDraw = 0;
  const bigCache = new Map();     // big pictures take a moment to make, so keep them

  const CLS = { ok: 'Healthy', mid: 'Check', bad: 'Unhealthy', none: 'No plant found' };
  const PILL = { ok: 'Looks healthy', mid: 'Check this plant', bad: 'Unhealthy plant', none: 'No plant found' };
  const DOT = { ok: 'h-ok', mid: 'h-mid', bad: 'h-bad', none: '' };

  const photo = () => s && s.photos.find(p => p.id === ui.pid);
  const isLive = () => {
    const m = Rover.state && Rover.state.mission;
    return !!(s && m && m.sid === s.id && m.state !== 'done');
  };
  const shortDate = ms => new Date(ms).toLocaleDateString(locale(), { day: 'numeric', month: 'short' });
  const sameDay = (a, b) => new Date(a).toDateString() === new Date(b).toDateString();

  // The plant that most needs a look is the one shown first.
  function defaultPid() {
    const scored = s.photos.filter(p => p.score != null).sort((a, b) => a.score - b.score);
    return (scored[0] || s.photos[0] || {}).id || null;
  }

  // ---------------------------------------------------------------- pieces of the page
  function topHtml() {
    const end = s.end || (isLive() ? Date.now() : s.start);
    const bits = [fmtDayLong(s.start), fmtTime(s.start) + '–' + (s.end ? fmtTime(end) : t('now'))];
    if (!s.noMap) bits.push(t('{n} m driven', { n: Math.round(s.dist || 0) }));
    return `<div class="tt"><h1>${esc(sessionName(s))}</h1><div class="meta num">${esc(bits.join(' · '))}</div></div>
      <div class="sp"></div>
      <button class="tbtn" data-act="fetch"><span class="i">sync</span>${esc(t('Get new photos'))}</button>
      <button class="tbtn" data-act="csv"><span class="i">table_view</span>${esc(t('Export CSV'))}</button>
      <button class="tbtn p" data-act="report"><span class="i">picture_as_pdf</span>${esc(t('Make report'))}</button>`;
  }

  function summaryHtml() {
    const st = sessionStats(s);
    const soils = s.photos.filter(p => p.soil != null).sort((a, b) => a.d - b.d || a.t - b.t);
    const lo = Math.min(...soils.map(p => p.soil)), hi = Math.max(...soils.map(p => p.soil));
    // Bar height shows wetness along the route; the lowest reading still gets a small bar.
    const spark = soils.map(p => `<i style="height:${Math.round(22 + 78 * (p.soil - lo) / ((hi - lo) || 1))}%" title="${esc(t('Photo {n}', { n: p.n }))} · ${pct(p.soil)}"></i>`).join('');
    const dr = st.driest;
    const dis = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(s.photos) : [];
    const disHtml = dis.length ? `<div class="ai-dis">
        <span class="ai-dis-lab">${esc(t('Diseases found'))}</span>
        <div class="ai-dis-chips">${dis.map(d => `<span class="ai-chip sick"><span class="i">coronavirus</span><span class="ai-n">${esc(d.label)}</span><b class="num">×${d.count}</b></span>`).join('')}</div>
      </div>` : '';
    return `
      <div><div class="lab">${esc(t('Leaf health'))}</div><div class="big num">${st.avg ?? '—'}<small>/ 100</small></div></div>
      <div class="vr"></div>
      <div><div class="lab">${esc(t('{n} photos', { n: st.n }))}</div>
        <div class="stack">${st.ok + st.mid + st.bad ? `<i style="flex:${st.ok};background:var(--leaf)"></i><i style="flex:${st.mid};background:var(--amber)"></i><i style="flex:${st.bad};background:var(--brown)"></i>` : '<i style="flex:1;background:var(--line)"></i>'}</div>
        <div class="keys"><span><i class="dot h-ok"></i>${esc(t('{n} healthy', { n: st.ok }))}</span><span><i class="dot h-mid"></i>${esc(t('{n} check', { n: st.mid }))}</span><span><i class="dot h-bad"></i>${esc(t('{n} unhealthy', { n: st.bad }))}</span></div></div>
      <div class="vr"></div>
      <div class="grow"><div class="lab">${esc(t('Soil along the route'))}</div><div class="spark">${spark || `<span class="muted">${esc(t('No soil readings'))}</span>`}</div></div>
      <div><div class="lab">${esc(t('Driest spot'))}</div><div class="big num" style="font-size:28px">${dr ? pct(dr.soil) : '—'}${dr && dr.row ? `<small>${esc(t('row {n}', { n: dr.row }))}</small>` : ''}</div></div>
      ${disHtml}`;
  }

  function legendHtml() {
    if (ui.map === 'soil') return `<span>${esc(t('Dry'))}<i class="grad" style="background:linear-gradient(90deg,${FieldMap.soilColour(10)},${FieldMap.soilColour(65)})"></i>${esc(t('Wet'))}</span>`;
    if (ui.map === 'path') return `<span><span class="i" style="font-size:16px">route</span>${esc(t('Route driven'))}</span>`;
    return `<span><i class="dot h-ok"></i>${esc(t('Healthy'))}</span><span><i class="dot h-mid"></i>${esc(t('Check'))}</span><span><i class="dot h-bad"></i>${esc(t('Unhealthy'))}</span>`;
  }

  function mapHtml() {
    const seg = [['leaf', 'Leaf health'], ['soil', 'Soil'], ['path', 'Path']]
      .map(([k, l]) => `<button data-map="${k}" class="${ui.map === k ? 'on' : ''}">${esc(t(l))}</button>`).join('');
    let inner;
    if (s.noMap) inner = `<div class="nomap"><span class="i">location_off</span>${esc(t('No map for these photos'))}</div>`;
    else if (typeof FieldMap === 'undefined') inner = `<div class="nomap"><span class="i">map</span>${esc(t('Map not available'))}</div>`;
    else inner = FieldMap.svg(s, { orient: 'landscape', mode: ui.map, selected: ui.pid, live: isLive() });
    return `<div class="mtop"><div class="lg">${s.noMap ? '' : legendHtml()}</div><div class="seg">${seg}</div></div><div class="mbox">${inner}</div>`;
  }

  function tableHtml() {
    if (!s.photos.length) return `<div class="skel">${esc(t('No photos yet'))}</div>`;
    const rows = s.photos.slice().sort((a, b) => a.t - b.t).map(p => `
      <tr data-pid="${esc(p.id)}" class="${p.id === ui.pid ? 'sel' : ''}">
        <td><img src="${Photos.thumb(p)}" alt=""></td>
        <td>${esc(t('Photo {n}', { n: p.n }))}${p.note ? '<span class="i" title="note">sticky_note_2</span>' : ''}</td>
        <td class="num">${fmtTime(p.t)}</td>
        <td>${p.row ? esc(t('Row {n}', { n: p.row })) : '—'}</td>
        <td class="num">${pct(p.soil)}</td>
        <td><span class="tl"><i class="dot ${DOT[p.cls || 'none']}"></i>${p.score != null ? p.score + ' ' : ''}${esc(t(CLS[p.cls || 'none']))}</span></td>
        <td>${typeof AI !== 'undefined' && p.ai ? AI.chipHtml(p.ai, { conf: false }) : '—'}</td>
      </tr>`).join('');
    return `<table><thead><tr><th></th><th>${esc(t('Photo'))}</th><th>${esc(t('Time'))}</th><th>${esc(t('Where'))}</th><th>${esc(t('Soil'))}</th><th>${esc(t('Leaf health'))}</th><th>${esc(t('Diagnosis (AI)'))}</th></tr></thead><tbody>${rows}</tbody></table>`;
  }

  function detailHtml() {
    const p = photo();
    if (!p) return `<div class="st-empty"><span class="i">photo_camera</span>${esc(t('Photos appear here as the rover takes them.'))}</div>`;
    const cls = p.cls || 'none';
    const r = Photos.result(p);
    const tog = [['photo', 'Photo'], ['compare', 'Compare'], ['map', 'Colour map'], ['cutout', 'Leaf only']]
      .map(([k, l]) => `<button data-img="${k}" class="${ui.img === k ? 'on' : ''}">${esc(t(l))}</button>`).join('');
    const remarks = insight(s, p).map(x => t(x)).join(' ');
    const early = p.x != null ? sameSpot(p, s.id).filter(q => q.t < p.t).slice(-2) : [];
    const same = early.length ? `<div class="same">${early.concat([{ ...p, sid: s.id, cur: true }]).map(q => `
        <button data-sid="${esc(q.sid)}" data-pid="${esc(q.id)}" class="${q.cur ? 'cur' : ''}">
          <img data-thumb="${esc(q.sid)}|${esc(q.id)}" src="${Photos.thumb(q)}" alt="">
          <div class="num"><i class="dot ${DOT[q.cls || 'none']}"></i><span class="sc-${esc(q.id)}">${q.score ?? '—'}</span> · ${esc(sameDay(q.t, Date.now()) ? t('today') : shortDate(q.t))}</div>
        </button>`).join('')}</div>` : `<div class="muted">${esc(t('No earlier photos of this spot yet.'))}</div>`;
    return `
      <div class="dh"><b>${esc(t('Photo {n}', { n: p.n }))}</b><div class="tog">${tog}</div></div>
      <div class="imgs${ui.img === 'compare' ? ' cmp' : ui.img === 'cutout' ? ' cut' : ''}">
        <img class="base" src="${Photos.thumb(p)}" alt="">
        ${ui.img === 'compare' ? `<img class="over" alt="" style="clip-path:inset(0 0 0 ${ui.split}%)">
        <div class="split" style="left:${ui.split}%"><i><span class="i" style="font-size:18px">code</span></i></div>` : ''}
      </div>
      <div class="sc"><div class="n num">${p.score ?? '—'}<small>/ 100</small></div><span class="pill ${cls}"><i class="dot ${DOT[cls]}"></i>${esc(t(PILL[cls]))}</span></div>
      <div>
        <div class="mix"><i style="width:${p.green || 0}%;background:var(--leaf)"></i><i style="width:${p.yellow || 0}%;background:var(--amber)"></i><i style="width:${p.brown || 0}%;background:var(--brown)"></i></div>
        <div class="keys num" style="justify-content:space-between"><span>${esc(t('Green {v}', { v: p.green || 0 }))}</span><span>${esc(t('Yellow {v}', { v: p.yellow || 0 }))}</span><span>${esc(t('Brown {v}', { v: p.brown || 0 }))}</span></div>
      </div>
      ${typeof AI !== 'undefined' ? AI.cardHtml(p.ai, r && r.seg ? r.seg.coverage : null) : ''}
      <div class="facts"><div>${esc(t('Soil'))}<b class="num">${pct(p.soil)}</b></div><div>${esc(t('Camera'))}<b class="num">${p.pan != null ? esc(t('Pan {a}°', { a: p.pan })) : '—'}</b></div><div>${esc(t('Taken'))}<b class="num">${fmtTime(p.t, true)}</b></div></div>
      <div><div class="lab">${esc(t('Same spot, earlier'))}</div>${same}</div>
      ${remarks ? `<div class="note">${esc(remarks)}</div>` : ''}
      <textarea class="unote" placeholder="${esc(t('Add a note…'))}">${esc(p.note || '')}</textarea>`;
  }

  // ---------------------------------------------------------------- drawing
  const part = sel => root && $(sel, root);
  function drawTop() { const el = part('.top'); if (el) el.innerHTML = topHtml(); }
  function drawSummary() { const el = part('.summary'); if (el) el.innerHTML = summaryHtml(); }
  function drawMap() { const el = part('.mapp'); if (el) el.innerHTML = mapHtml(); lastMapDraw = Date.now(); }
  function drawTable(scroll) {
    const el = part('.tablep'); if (!el) return;
    const keep = el.scrollTop;
    el.innerHTML = tableHtml();
    el.scrollTop = keep;
    if (scroll) { const tr = $('tr.sel', el); if (tr) scrollRowIntoView(el, tr); }
  }
  // Like scrollIntoView, but only scrolls the table box (not the whole page), and leaves room for the header.
  function scrollRowIntoView(box, tr) {
    const head = $('thead', box) ? $('thead', box).offsetHeight : 0;
    const top = tr.offsetTop - head, bottom = tr.offsetTop + tr.offsetHeight;
    if (top < box.scrollTop) box.scrollTop = top;
    else if (bottom > box.scrollTop + box.clientHeight) box.scrollTop = bottom - box.clientHeight;
  }

  function drawDetail() {
    const el = part('.detail'); if (!el) return;
    el.innerHTML = detailHtml();
    const p = photo(); if (!p) return;
    const my = run, pid = p.id;
    const still = () => my === run && ui.pid === pid && root && root.isConnected;
    // Sharp pictures replace the small thumbnail as soon as they are ready.
    const base = $('.imgs .base', el), over = $('.imgs .over', el);
    big(p, ui.img).then(src => { if (still() && base.isConnected) base.src = src; });
    if (over) big(p, 'map').then(src => { if (still() && over.isConnected) over.src = src; });
    // Thumbnails + scores of the same spot in other sessions (those may not be analysed yet).
    $$('img[data-thumb]', el).forEach(async img => {
      const [sid, qid] = img.dataset.thumb.split('|');
      const q = (Sessions.get(sid) || { photos: [] }).photos.find(x => x.id === qid);
      if (!q) return;
      await Photos.prepare(q);
      if (!img.isConnected) return;
      img.src = Photos.thumb(q);
      const r = Photos.result(q), sc = img.parentElement.querySelector('.num');
      if (r) {
        Object.assign(q, { score: r.score, cls: r.cls });
        if (r.ai) { q.ai = r.ai; if (typeof AI !== 'undefined' && AI.combine) q.cls = AI.combine(q.cls, r.ai); }
      }
      if (r && sc) sc.innerHTML = `<i class="dot ${DOT[q.cls] || ''}"></i>${q.score ?? '—'} · ${esc(sameDay(q.t, Date.now()) ? t('today') : shortDate(q.t))}`;
    });
  }

  function big(p, mode) {
    const suffix = mode === 'map' ? ':c' : mode === 'cutout' ? ':k' : ':p';
    const k = p.id + suffix;
    if (!bigCache.has(k)) {
      const job = mode === 'cutout'
        ? Photos.prepare(p).then(() => Photos.cutout(p)).then(u => u || Photos.big(p, false))
        : Photos.big(p, mode === 'map');
      bigCache.set(k, job.catch(() => Photos.thumb(p)));
    }
    return bigCache.get(k);
  }

  function drawAll() { drawTop(); drawSummary(); drawMap(); drawTable(true); drawDetail(); }

  function select(pid, fromTable) {
    if (!pid || pid === ui.pid) return;
    ui.pid = pid;
    Studio.params.pid = pid;
    Studio.remember();
    drawMap();
    // Move the highlight without rebuilding the table (keeps the scroll position calm).
    const box = part('.tablep');
    $$('tr.sel', box).forEach(tr => tr.classList.remove('sel'));
    const tr = box && $(`tr[data-pid="${CSS.escape(pid)}"]`, box);
    if (tr) { tr.classList.add('sel'); if (!fromTable) scrollRowIntoView(box, tr); }
    drawDetail();
  }

  // ---------------------------------------------------------------- buttons
  async function fetchNew(btn) {
    btn.disabled = true;
    const ic = $('.i', btn); ic.classList.add('spin');
    try {
      const rv = Rover.get();
      if (!Rover.state.connected) throw new Error('offline');
      const before = Sessions.allPhotos().length;
      const got = (await rv.fetchPhotos()) || [];
      if (Rover.state.kind === 'demo') {
        // The pretend rover has nothing to download, so make today's check once (like a mission you did this morning).
        const today = Sessions.all().find(x => sameDay(x.start, Date.now()));
        if (today) Studio.toast(t('Up to date'));
        else {
          let n = Sessions.all().length;
          while (Sessions.get('s' + (900 + n))) n++;
          const ns = Sessions.makeSession("Today's check", Date.now() - 25 * 60e3, 1, 3, 0, 900 + n);
          Sessions.add(ns);
          Studio.toast(t('{n} new photos', { n: ns.photos.length }));
          ui.pid = null;
          Studio.go('sessions', { sid: ns.id });
          return;
        }
      } else {
        const added = Sessions.allPhotos().length - before;
        if (!added) Studio.toast(t('Up to date'));
        else {
          Studio.toast(t('{n} new photos', { n: added }));
          const newest = got.slice().sort((a, b) => b.start - a.start)[0];
          if (newest) { ui.pid = null; Studio.go('sessions', { sid: newest.id }); return; }
        }
      }
    } catch (e) {
      console.warn(e);
      Studio.toast(t("Can't reach the rover"), { kind: 'bad' });
    }
    if (btn.isConnected) { btn.disabled = false; ic.classList.remove('spin'); }
  }

  function exportCsv() {
    const cell = v => {
      v = v == null ? '' : String(v);
      return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
    };
    const two = n => String(n).padStart(2, '0');
    const stamp = ms => { const d = new Date(ms); return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())} ${two(d.getHours())}:${two(d.getMinutes())}:${two(d.getSeconds())}`; };
    const label = { ok: 'healthy', mid: 'check', bad: 'unhealthy', none: 'no plant' };
    const rows = [['photo', 'time', 'row', 'x_m', 'y_m', 'soil_pct', 'leaf_score', 'green', 'yellow', 'brown', 'label', 'ai_crop', 'ai_disease', 'ai_confidence', 'note']];
    for (const p of s.photos.slice().sort((a, b) => a.t - b.t)) {
      const aiCrop = p.ai && p.ai.crop ? p.ai.crop : '';
      const aiDis = p.ai ? (p.ai.key === 'no_leaf' ? 'no leaf' : p.ai.healthy ? 'healthy' : (p.ai.name || p.ai.key || '')) : '';
      const aiConf = p.ai && p.ai.conf != null ? Math.round(p.ai.conf * 100) : '';
      rows.push([p.n, stamp(p.t), p.row, p.x != null ? p.x.toFixed(2) : '', p.y != null ? p.y.toFixed(2) : '', p.soil, p.score,
        p.green, p.yellow, p.brown, label[p.cls || 'none'], aiCrop, aiDis, aiConf, p.note || '']);
    }
    // The BOM at the start makes Excel read Turkish letters correctly.
    const csv = '﻿' + rows.map(r => r.map(cell).join(',')).join('\r\n') + '\r\n';
    const slug = (s.name || 'session').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'session';
    Studio.download(`tarlai-${slug}-${stamp(s.start).slice(0, 10)}.csv`, csv, 'text/csv');
    Studio.toast(t('CSV saved'));
  }

  // ---------------------------------------------------------------- events
  function onClick(e) {
    const b = e.target.closest('button, tr[data-pid], .pin');
    if (!b) return;
    if (b.dataset.act === 'fetch') return fetchNew(b);
    if (b.dataset.act === 'csv') return exportCsv();
    if (b.dataset.act === 'report') return Studio.go('reports', { sid: s.id });
    if (b.dataset.map) { ui.map = b.dataset.map; return drawMap(); }
    if (b.dataset.img) { ui.img = b.dataset.img; return drawDetail(); }
    if (b.matches('tr[data-pid]')) return select(b.dataset.pid, true);
    if (b.classList.contains('pin')) return select(b.dataset.pid);
    if (b.dataset.sid && b.dataset.pid) {       // "same spot, earlier" picture
      if (b.dataset.sid === s.id) return;
      ui.pid = b.dataset.pid;
      return Studio.go('sessions', { sid: b.dataset.sid, pid: b.dataset.pid });
    }
  }

  // Compare slider: drag anywhere on the picture to move the split line.
  function onPointerDown(e) {
    const box = e.target.closest('.imgs.cmp');
    if (!box) return;
    e.preventDefault();
    box.setPointerCapture(e.pointerId);
    const move = ev => {
      const r = box.getBoundingClientRect();
      ui.split = clamp(Math.round((ev.clientX - r.left) / r.width * 1000) / 10, 0, 100);
      const over = $('.over', box), split = $('.split', box);
      if (over) over.style.clipPath = `inset(0 0 0 ${ui.split}%)`;
      if (split) split.style.left = ui.split + '%';
    };
    move(e);
    const up = () => { box.removeEventListener('pointermove', move); box.removeEventListener('pointerup', up); box.removeEventListener('pointercancel', up); };
    box.addEventListener('pointermove', move);
    box.addEventListener('pointerup', up);
    box.addEventListener('pointercancel', up);
  }

  // The user's note is saved when the text box loses focus.
  function onBlur(e) {
    if (!e.target.classList || !e.target.classList.contains('unote')) return;
    const p = photo();
    if (!p || (p.note || '') === e.target.value) return;
    p.note = e.target.value;
    Sessions.update(s);
    drawTable();
    Studio.toast(t('Note saved'));
  }

  // Up / down arrow keys walk through the photos (handy when checking many).
  function onKey(e) {
    if (!root || !root.isConnected || /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    const list = s.photos.slice().sort((a, b) => a.t - b.t);
    const i = list.findIndex(p => p.id === ui.pid);
    const next = list[clamp(i + (e.key === 'ArrowDown' ? 1 : -1), 0, list.length - 1)];
    if (next) { e.preventDefault(); select(next.id); }
  }

  // ---------------------------------------------------------------- the view
  Studio.view('sessions', {
    render(main, params) {
      const my = ++run;
      root = main;
      // The asked-for session, else the one looked at last, else the newest.
      const sid = [params.sid, ui.sid].find(x => x && Sessions.get(x)) || (Sessions.latest() || {}).id;
      if (sid !== ui.sid) { ui.sid = sid; ui.pid = null; }
      if (params.pid) ui.pid = params.pid;
      s = sid ? Sessions.get(sid) : null;
      if (s && s.photos.length && !Photos.thumb(s.photos[0])) bigCache.clear();

      if (!s) {
        main.innerHTML = `<div class="top"><div class="tt"><h1>${esc(t('Sessions'))}</h1></div></div>
          <div class="st-empty"><span class="i">map</span><b>${esc(t('No sessions yet'))}</b>${esc(t('Run a mission with the rover, then get the new photos.'))}</div>`;
        return;
      }
      params.sid = s.id;

      main.innerHTML = `<div class="top"></div>
        <div class="st-body"><div class="grid">
          <div class="col">
            <div class="panel summary"></div>
            <div class="panel mapp"></div>
            <div class="panel tablep"><div class="skel"><span class="i">progress_activity</span>${esc(t('Checking leaves…'))}</div></div>
          </div>
          <div class="panel detail"></div>
        </div></div>`;
      drawTop();
      main.addEventListener('click', onClick);
      main.addEventListener('pointerdown', onPointerDown);
      main.addEventListener('focusout', onBlur);
      document.addEventListener('keydown', onKey);
      // #main is shared by every view, so take our listeners off again when we leave.
      offs.push(() => {
        main.removeEventListener('click', onClick);
        main.removeEventListener('pointerdown', onPointerDown);
        main.removeEventListener('focusout', onBlur);
        document.removeEventListener('keydown', onKey);
      });

      // Live mission on this session: new photos and the rover's position appear as they happen.
      offs.push(Rover.on('photo', ev => {
        if (my !== run || !ev.session || ev.session.id !== s.id) return;
        s = Sessions.get(s.id) || s;
        if (!ui.pid) ui.pid = ev.photo.id;
        drawTop(); drawSummary(); drawMap(); drawTable();
        // Don't throw away a note the user is typing.
        if (!photo() || !root.contains(document.activeElement) || document.activeElement.tagName !== 'TEXTAREA') {
          if (!$('.detail .dh', root)) drawDetail();
        }
      }));
      offs.push(Rover.on('mission', () => { if (my === run && s) { s = Sessions.get(s.id) || s; drawTop(); drawMap(); } }));
      offs.push(Rover.on('status', () => { if (my === run && isLive() && Date.now() - lastMapDraw > 1000) drawMap(); }));

      // Leaf scores need the pictures; analyse them first (fast after the first time).
      analyseSession(s).then(() => {
        if (my !== run) return;
        if (!ui.pid || !photo()) ui.pid = defaultPid();
        params.pid = ui.pid;
        Studio.remember();
        drawAll();
      }).catch(err => { console.error(err); if (my === run) drawAll(); });
    },
    leave() {
      run++;
      offs.forEach(f => f && f());
      offs = [];
      root = null;
    },
  });
})();
