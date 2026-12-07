// tarlAI Studio – "Reports" view.
// Left: pick a session. Right: a live preview of a printable A4 report for it.
// "Print / Save as PDF" uses the browser's own print dialog (it can save PDFs too), so we need
// no PDF library. To print ONLY the report, we keep a copy of it in <div id="sr-print-root">
// directly under <body>; the print CSS (css/studio-reports.css) hides everything else.
(() => {
  let sid = null;          // session shown in the preview (kept when the language changes)
  let token = 0;           // makes a slow analysis of an old session not overwrite a newer one
  let mainEl = null;

  const clsName = c => ({ ok: 'Healthy', mid: 'Check', bad: 'Unhealthy' }[c] || 'No leaves found');
  // Demo session names are translated by the shell's sessionName(); a name the user typed stays as is.
  const nm = s => typeof sessionName === 'function' ? sessionName(s) : s.name;
  const photoNo = p => t('Photo {n}', { n: p.n });

  // ---------------------------------------------------------------- the report (pure HTML string)
  function reportHtml(s) {
    const st = sessionStats(s);
    const scored = s.photos.filter(p => p.score != null);
    const look = s.photos.filter(p => p.cls === 'mid' || p.cls === 'bad').sort((a, b) => a.score - b.score);
    const when = s.photos.length ? s.photos[s.photos.length - 1].t : s.start;
    const end = s.end || when;

    let map;
    if (s.noMap) map = `<div class="sr-nomap"><span class="i">location_off</span>${esc(t('No map for these photos'))}</div>`;
    else if (typeof FieldMap !== 'undefined') map = FieldMap.svg(s, { orient: 'landscape', mode: 'leaf' });
    else map = `<div class="sr-nomap">${esc(t('Map not available'))}</div>`;

    const bar = st.ok + st.mid + st.bad;
    const stack = bar ? `<div class="sr-stack">
        <i style="flex:${st.ok};background:var(--leaf)"></i><i style="flex:${st.mid};background:var(--amber)"></i><i style="flex:${st.bad};background:var(--brown)"></i></div>` : '';
    const dis = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(s.photos) : [];
    const hasAI = typeof AI !== 'undefined' && s.photos.some(p => p.ai);

    const lookRows = look.map(p => `<tr>
        <td><img src="${Photos.thumb(p)}" alt=""></td>
        <td class="sr-b">${esc(photoNo(p))}<small>${esc(fmtTime(p.t))}</small></td>
        <td>${p.row != null ? esc(t('Row {n}', { n: p.row })) : '—'}</td>
        <td class="num">${esc(pct(p.soil))}</td>
        <td class="num"><span class="sr-tl"><i class="dot h-${p.cls}"></i>${p.score} ${esc(t(clsName(p.cls)))}</span></td>
        <td>${typeof AI !== 'undefined' && p.ai ? AI.chipHtml(p.ai) : '—'}</td>
        <td class="sr-ins">${esc(insight(s, p).map(x => t(x)).join(' ') || t('Have a closer look at this plant.'))}${p.note ? `<div class="sr-note"><span class="i">sticky_note_2</span>${esc(p.note)}</div>` : ''}</td>
      </tr>`).join('');

    const grid = s.photos.map(p => `<figure>
        <img src="${Photos.thumb(p)}" alt="">
        <figcaption><i class="dot h-${p.cls || 'none'}"></i>${esc(photoNo(p))}<b class="num">${p.score != null ? p.score : '—'}</b></figcaption>
      </figure>`).join('');

    return `<article class="sr-page">
      <header class="sr-head">
        <div class="sr-brand"><img src="assets/tarlai-mark.svg" alt=""><div><b>tarlAI</b><small>${esc(t('Field report'))}</small></div></div>
        <div class="sr-made">${esc(t('Made {d}', { d: fmtDayLong(Date.now()) + ' · ' + fmtTime(Date.now()) }))}</div>
      </header>

      <section class="sr-title">
        <h2>${esc(nm(s))}</h2>
        <div class="sr-facts">
          <span><span class="i">calendar_today</span>${esc(fmtDayLong(s.start))}</span>
          <span><span class="i">schedule</span>${esc(fmtTime(s.start))}–${esc(fmtTime(end))}</span>
          <span><span class="i">route</span>${esc(t('{n} m driven', { n: Math.round(s.dist || 0) }))}</span>
          <span><span class="i">photo_camera</span>${esc(t('{n} photos', { n: s.photos.length }))}</span>
        </div>
      </section>

      <section class="sr-sum">
        <div><div class="sr-lab">${esc(t('Average leaf health'))}</div><div class="sr-big num">${st.avg ?? '—'}<small>/ 100</small></div></div>
        <div><div class="sr-lab">${esc(t('{n} photos checked', { n: scored.length }))}</div>${stack}
          <div class="sr-keys"><span><i class="dot h-ok"></i>${esc(t('{n} healthy', { n: st.ok }))}</span><span><i class="dot h-mid"></i>${esc(t('{n} check', { n: st.mid }))}</span><span><i class="dot h-bad"></i>${esc(t('{n} unhealthy', { n: st.bad }))}</span></div></div>
        <div><div class="sr-lab">${esc(t('Average soil moisture'))}</div><div class="sr-big num">${pctHtml(st.soilAvg)}</div></div>
        <div><div class="sr-lab">${esc(t('Driest spot'))}</div><div class="sr-big num">${st.driest ? pctHtml(st.driest.soil) : '—'}${st.driest ? `<small class="sr-at">${esc(st.driest.row != null ? t('row {n}', { n: st.driest.row }) : photoNo(st.driest))}</small>` : ''}</div></div>
      </section>

      ${dis.length ? `
      <section class="sr-sec sr-dissec">
        <h3>${esc(t('Diseases found'))}<small>${esc(String(dis.reduce((a, d) => a + d.count, 0)))}</small></h3>
        <div class="sr-dischips">${dis.map(d => `<span class="ai-chip sick"><span class="i">coronavirus</span><span class="ai-n">${esc(d.label)}</span><b class="num">×${d.count}</b></span>`).join('')}</div>
      </section>` : ''}

      <section class="sr-sec sr-mapsec">
        <h3>${esc(t('Field map'))}<span class="sr-lg"><span><i class="dot h-ok"></i>${esc(t('Healthy'))}</span><span><i class="dot h-mid"></i>${esc(t('Check'))}</span><span><i class="dot h-bad"></i>${esc(t('Unhealthy'))}</span></span></h3>
        <div class="sr-map">${map}</div>
      </section>

      <section class="sr-sec sr-looksec">
        <h3>${esc(t('Plants that need a look'))}<small>${esc(String(look.length))}</small></h3>
        ${look.length ? `<table class="sr-tab">
          <thead><tr><th></th><th>${esc(t('Photo'))}</th><th>${esc(t('Row'))}</th><th>${esc(t('Soil'))}</th><th>${esc(t('Leaf health'))}</th><th>${esc(t('Diagnosis (AI)'))}</th><th>${esc(t('What we noticed'))}</th></tr></thead>
          <tbody>${lookRows}</tbody></table>`
          : `<p class="sr-empty"><span class="i">eco</span>${esc(t('Every plant in this session looks healthy.'))}</p>`}
      </section>

      <section class="sr-sec sr-allsec">
        <h3>${esc(t('All photos'))}<small>${esc(String(s.photos.length))}</small></h3>
        ${s.photos.length ? `<div class="sr-grid">${grid}</div>` : `<p class="sr-empty">${esc(t('No photos in this session.'))}</p>`}
      </section>

      <footer class="sr-foot">
        <span class="i">info</span>
        <span>${esc(hasAI ? t('Colour check + AI guess, not a lab test.') : t('Leaf health is a colour estimate, not a disease diagnosis.'))}</span>
        <span class="sr-sp"></span><span>tarlAI Studio</span>
      </footer>
    </article>`;
  }

  // ---------------------------------------------------------------- CSV export
  function csvOf(s) {
    const two = n => String(n).padStart(2, '0');
    const stamp = ms => { const d = new Date(ms); return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())} ${two(d.getHours())}:${two(d.getMinutes())}:${two(d.getSeconds())}`; };
    // Quote every text cell so commas or quotes inside a note can't break the columns.
    const q = v => v == null ? '' : typeof v === 'number' ? String(v) : '"' + String(v).replace(/"/g, '""') + '"';
    const label = c => ({ ok: 'healthy', mid: 'check', bad: 'unhealthy' }[c] || 'none');
    const head = 'photo,time,row,x_m,y_m,soil_pct,leaf_score,green_pct,yellow_pct,brown_pct,label,ai_crop,ai_disease,ai_confidence,note';
    const rows = s.photos.map(p => {
      const aiCrop = p.ai && p.ai.crop ? p.ai.crop : null;
      const aiDis = p.ai ? (p.ai.key === 'no_leaf' ? 'no leaf' : p.ai.healthy ? 'healthy' : (p.ai.name || p.ai.key || '')) : null;
      const aiConf = p.ai && p.ai.conf != null ? Math.round(p.ai.conf * 100) : null;
      return [p.n, q(stamp(p.t)), p.row, p.x != null ? +p.x.toFixed(2) : null, p.y != null ? +p.y.toFixed(2) : null,
        p.soil, p.score, p.green, p.yellow, p.brown, q(label(p.cls)), q(aiCrop), q(aiDis), aiConf, q(p.note || '')]
        .map(v => typeof v === 'number' ? String(v) : v ?? '').join(',');
    });
    return [head, ...rows].join('\r\n') + '\r\n';
  }
  const fileBase = s => 'tarlai-' + (s.name || 'session').toLowerCase().replace(/[^a-z0-9ğüşıöç]+/gi, '-').replace(/^-|-$/g, '') + '-' + new Date(s.start).toISOString().slice(0, 10);

  // ---------------------------------------------------------------- print copy under <body>
  function printRoot() {
    let r = document.getElementById('sr-print-root');
    if (!r) { r = document.createElement('div'); r.id = 'sr-print-root'; document.body.appendChild(r); }
    return r;
  }

  // ---------------------------------------------------------------- view
  function listHtml(all) {
    if (!all.length) return `<p class="sr-empty">${esc(t('No sessions yet.'))}</p>`;
    return all.map(s => `<button class="sr-item${s.id === sid ? ' on' : ''}" data-sid="${esc(s.id)}">
        <span class="i">description</span><span class="sr-it"><b>${esc(nm(s))}</b><small>${esc(fmtDay(s.start))} · ${esc(t('{n} photos', { n: s.photos.length }))}</small></span>
      </button>`).join('');
  }

  async function showPreview() {
    const s = Sessions.get(sid);
    const box = $('.sr-preview', mainEl);
    const my = ++token;
    if (!s) { box.innerHTML = `<p class="sr-empty">${esc(t('Pick a session on the left.'))}</p>`; printRoot().innerHTML = ''; return; }
    $('h1', mainEl).textContent = t('Report: {name}', { name: nm(s) });
    box.innerHTML = `<div class="sr-wait"><span class="i">hourglass_top</span>${esc(t('Checking the photos…'))}</div>`;
    await analyseSession(s);          // fills score / colour split (cached after the first time)
    if (my !== token || !mainEl) return;
    box.innerHTML = reportHtml(s);
    // A second, separate copy for printing (built again so the map's SVG ids are unique).
    printRoot().innerHTML = reportHtml(s);
  }

  Studio.view('reports', {
    render(main, params = {}) {
      const all = Sessions.all();
      if (params.sid && Sessions.get(params.sid)) sid = params.sid;
      if (!sid || !Sessions.get(sid)) sid = all[0] ? all[0].id : null;
      // Our own root element: the click listener lives on it, so a re-render never stacks listeners.
      main.innerHTML = '<div class="sr-root sr-reports"></div>';
      main = mainEl = main.firstElementChild;
      main.innerHTML = `
        <div class="top">
          <div><h1>${esc(t('Reports'))}</h1><div class="meta">${esc(t('A clean page you can print or save as PDF'))}</div></div>
          <div class="sp"></div>
          <button class="tbtn" data-act="csv"><span class="i">table_view</span>${esc(t('Export CSV'))}</button>
          <button class="tbtn p" data-act="print"><span class="i">print</span>${esc(t('Print / Save as PDF'))}</button>
        </div>
        <div class="sr-body">
          <div class="panel sr-list"><div class="sr-lh">${esc(t('Sessions'))}</div><div class="sr-items">${listHtml(all)}</div></div>
          <div class="sr-desk"><div class="sr-preview"></div></div>
        </div>`;

      main.addEventListener('click', e => {
        const it = e.target.closest('.sr-item');
        if (it) {
          sid = it.dataset.sid;
          $$('.sr-item', main).forEach(b => b.classList.toggle('on', b === it));
          showPreview();
          return;
        }
        const b = e.target.closest('[data-act]');
        if (!b) return;
        const s = Sessions.get(sid);
        if (!s) { Studio.toast(t('Pick a session on the left.')); return; }
        if (b.dataset.act === 'csv') {
          analyseSession(s).then(() => {
            // "﻿" tells Excel the file is UTF-8, so Turkish letters in notes show correctly.
            Studio.download(fileBase(s) + '.csv', '﻿' + csvOf(s), 'text/csv');
            Studio.toast(t('CSV saved'));
          });
        } else if (b.dataset.act === 'print') {
          if ($('.sr-wait', main)) { Studio.toast(t('Checking the photos…')); return; }
          // The page title becomes the suggested PDF file name.
          const old = document.title;
          document.title = fileBase(s);
          window.print();
          document.title = old;
        }
      });
      showPreview();
    },
    leave() {
      token++;
      mainEl = null;
      const r = document.getElementById('sr-print-root');
      if (r) r.remove();
    },
  });

  // Exposed for testing / other views (e.g. "Make report" on the Sessions view can call Studio.go('reports', {sid})).
  window.StudioReports = { csvOf, reportHtml };
})();
