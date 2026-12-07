// Studio view "Trends": how the field changes from one session to the next.
//   - KPI strip (sessions, photos, average leaf health, average soil)
//   - chart: average leaf health (line, dots coloured by class) and average soil (blue bars) per session
//   - table: every crop row, latest session compared with the one before
//   - "Spots getting worse": same place on the route, score dropped by 10 or more since the last visit
// The chart is plain hand-written SVG; its colours come from CSS classes so dark mode just works.
(() => {
  let run = 0, main = null, watcher = null;   // watcher: ResizeObserver on the chart box
  const WORSE_BY = 10;     // points a spot must lose before we list it

  const avgOf = arr => arr.length ? Math.round(arr.reduce((a, b) => a + b, 0) / arr.length) : null;

  // Arrow + number. `upIsGood` decides the colour: green when things got better.
  function delta(now, before, upIsGood = true) {
    if (now == null || before == null) return '';
    const d = now - before;
    if (d === 0) return `<span class="sv-delta same num">±0</span>`;
    const good = (d > 0) === upIsGood;
    return `<span class="sv-delta ${good ? 'good' : 'bad'} num"><span class="i f">${d > 0 ? 'arrow_drop_up' : 'arrow_drop_down'}</span>${Math.abs(d)}</span>`;
  }

  // Everything the view shows, worked out once after the pictures are analysed.
  function compute() {
    const sessions = Sessions.all().filter(s => s.photos.length).sort((a, b) => a.start - b.start);   // oldest first
    const per = sessions.map(s => ({ s, st: sessionStats(s) }));
    const photos = sessions.flatMap(s => s.photos);
    const scores = photos.map(p => p.score).filter(v => v != null);
    const soils = photos.map(p => p.soil).filter(v => v != null);
    const latest = per[per.length - 1], before = per[per.length - 2];

    // Per crop row: average leaf, average soil and the worst photo.
    function rowStats(s, r) {
      const ph = s.photos.filter(p => p.row === r);
      const scored = ph.filter(p => p.score != null);
      return {
        n: ph.length,
        leaf: avgOf(scored.map(p => p.score)),
        soil: avgOf(ph.map(p => p.soil).filter(v => v != null)),
        worst: scored.slice().sort((a, b) => a.score - b.score)[0],
      };
    }
    const rows = [];
    if (latest) for (let r = 1; r <= FIELD.ROWS; r++) {
      rows.push({ r, now: rowStats(latest.s, r), was: before ? rowStats(before.s, r) : null });
    }

    // Spots in the latest session that look worse than on their last earlier visit.
    const worse = [];
    if (latest) for (const p of latest.s.photos) {
      if (p.score == null) continue;
      const earlier = sameSpot(p, latest.s.id).filter(q => q.t < p.t && q.score != null);
      const last = earlier[earlier.length - 1];          // sameSpot() is sorted oldest first
      if (last && last.score - p.score >= WORSE_BY) worse.push({ p, q: last, drop: last.score - p.score });
    }
    worse.sort((a, b) => b.drop - a.drop);

    const diseases = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(photos) : [];

    return { sessions, per, photos, latest, before, rows, worse, diseases,
      avgLeaf: avgOf(scores), avgSoil: avgOf(soils) };
  }

  // ---------------------------------------------------------------- chart
  // Draws at the real pixel width of its box (not a stretched viewBox), so text stays crisp and the same size.
  function chartSvg(per, W) {
    const H = 280, L = 44, R = 20, T = 22, B = 50;
    const iw = W - L - R, ih = H - T - B;
    const n = per.length;
    const step = iw / Math.max(n, 1);
    const x = i => L + step * (i + .5);
    const y = v => T + ih - ih * v / 100;            // both series use 0-100
    const bw = Math.min(34, step * .42);
    let g = '';

    // horizontal grid + y labels
    for (const v of [0, 25, 50, 75, 100]) {
      g += `<line class="sv-gl${v === 0 ? ' base' : ''}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/>`;
      g += `<text class="sv-ax" x="${L - 10}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
    }
    // soil bars (behind the line)
    per.forEach(({ st }, i) => {
      if (st.soilAvg == null) return;
      g += `<rect class="sv-bar" x="${x(i) - bw / 2}" y="${y(st.soilAvg)}" width="${bw}" height="${y(0) - y(st.soilAvg)}" rx="5"/>`;
      g += `<text class="sv-bv" x="${x(i)}" y="${y(st.soilAvg) - 6}" text-anchor="middle">${pct(st.soilAvg)}</text>`;
    });
    // leaf health line + dots
    const pts = per.map(({ st }, i) => st.avg == null ? null : [x(i), y(st.avg), st.avg]).filter(Boolean);
    if (pts.length > 1) g += `<polyline class="sv-line" points="${pts.map(p => p[0] + ',' + p[1]).join(' ')}"/>`;
    pts.forEach(([px, py, v]) => {
      g += `<circle class="sv-pt c-${Leaf.classOf(v)}" cx="${px}" cy="${py}" r="7"/>`;
      g += `<text class="sv-lv" x="${px}" y="${py - 14}" text-anchor="middle">${v}</text>`;
    });
    // x labels: session name + day; skip some when there are many sessions
    const every = Math.ceil(n / Math.max(1, Math.floor(iw / 110)));
    per.forEach(({ s }, i) => {
      if (i % every && i !== n - 1) return;
      const name = sessionName(s);
      const short = name.length > 18 ? name.slice(0, 17) + '…' : name;
      g += `<text class="sv-xl" x="${x(i)}" y="${H - B + 20}" text-anchor="middle">${esc(short)}</text>`;
      g += `<text class="sv-ax" x="${x(i)}" y="${H - B + 36}" text-anchor="middle">${esc(fmtDay(s.start))}</text>`;
    });
    return `<svg class="sv-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img"
      aria-label="${esc(t('Leaf health and soil per session'))}">${g}</svg>`;
  }

  function drawChart(data) {
    const box = main && $('.sv-chartbox', main);
    if (!box) return;
    box.innerHTML = chartSvg(data.per, Math.max(320, box.clientWidth));
  }

  // ---------------------------------------------------------------- pieces of HTML
  function kpis(d) {
    const L = d.latest && d.latest.st, B = d.before && d.before.st;
    const sub = (txt, now, was) => `<div class="sv-ksub">${txt}${delta(now, was)}</div>`;
    return `<div class="panel summary sv-kpis">
      <div><div class="lab">${t('Sessions')}</div><div class="big num">${d.sessions.length}</div>
        <div class="sv-ksub">${d.sessions.length ? t('since {day}', { day: fmtDay(d.sessions[0].start) }) : ''}</div></div>
      <div class="vr"></div>
      <div><div class="lab">${t('Photos')}</div><div class="big num">${d.photos.length}</div>
        <div class="sv-ksub">${L ? t('{n} in the latest session', { n: L.n }) : ''}</div></div>
      <div class="vr"></div>
      <div><div class="lab">${t('Average leaf health')}</div><div class="big num">${d.avgLeaf ?? '—'}<small>/ 100</small></div>
        ${L ? sub(t('Latest: {n}', { n: L.avg ?? '—' }), L.avg, B && B.avg) : ''}</div>
      <div class="vr"></div>
      <div><div class="lab">${t('Average soil moisture')}</div><div class="big num sv-soiltxt">${pctHtml(d.avgSoil)}</div>
        ${L ? sub(t('Latest: {pct}', { pct: L.soilAvg ?? '—' }), L.soilAvg, B && B.soilAvg) : ''}</div>
    </div>`;
  }

  function rowTable(d) {
    if (!d.latest) return '';
    const head = d.before
      ? t('{a} compared with {b}', { a: esc(sessionName(d.latest.s)), b: esc(sessionName(d.before.s)) })
      : t('{a} (no earlier session to compare with yet)', { a: esc(sessionName(d.latest.s)) });
    const cell = (now, was, fmt) => now == null ? '<span class="sv-was">—</span>'
      : `<b class="num">${fmt(now)}</b>${was != null ? `<span class="sv-was num">${t('was {x}', { x: fmt(was) })}</span>` : ''}`;
    const rows = d.rows.map(({ r, now, was }) => {
      const w = now.worst;
      const worst = w ? `<button class="sv-worst" data-sid="${esc(d.latest.s.id)}" data-pid="${esc(w.id)}">
          <img src="${Photos.thumb(w)}" alt=""><span class="tl"><i class="dot h-${w.cls}"></i>${w.score}</span>
          <span class="sv-was">${t('Photo {n}', { n: w.n })}</span></button>` : '<span class="sv-was">—</span>';
      return `<tr><td><span class="tl">${t('Row {n}', { n: r })}</span></td>
        <td>${cell(now.leaf, was && was.leaf, v => v)} ${delta(now.leaf, was && was.leaf)}</td>
        <td>${cell(now.soil, was && was.soil, pct)} ${delta(now.soil, was && was.soil)}</td>
        <td>${worst}</td></tr>`;
    }).join('');
    return `<div class="panel sv-rows">
      <div class="sv-ph"><b>${t('Row by row')}</b><span>${head}</span></div>
      <table><tr><th>${t('Row')}</th><th>${t('Leaf health')}</th><th>${t('Soil')}</th><th>${t('Worst photo')}</th></tr>${rows}</table>
    </div>`;
  }

  function worseList(d) {
    let inner;
    if (!d.before) inner = `<div class="sv-none"><span class="i">history</span>${t('After the next mission you can see here which spots got worse.')}</div>`;
    else if (!d.worse.length) inner = `<div class="sv-none good"><span class="i f">check_circle</span>${t('No spot dropped by {n} points or more since the last visit.', { n: WORSE_BY })}</div>`;
    else inner = d.worse.map(({ p, q, drop }) => `
      <button class="sv-spot" data-sid="${esc(d.latest.s.id)}" data-pid="${esc(p.id)}">
        <div class="sv-pair">
          <figure><img src="${Photos.thumb(q)}" alt=""><figcaption class="num"><i class="dot h-${q.cls}"></i>${q.score} · ${esc(fmtDay(q.t))}</figcaption></figure>
          <span class="i sv-arr">arrow_forward</span>
          <figure><img src="${Photos.thumb(p)}" alt=""><figcaption class="num"><i class="dot h-${p.cls}"></i>${p.score} · ${esc(fmtDay(p.t))}</figcaption></figure>
        </div>
        <div class="sv-spotinfo"><b>${t('Photo {n}', { n: p.n })}${p.row ? ' · ' + t('Row {n}', { n: p.row }) : ''}</b>
          <span class="sv-delta bad num"><span class="i f">arrow_drop_down</span>${drop}</span></div>
      </button>`).join('');
    return `<div class="panel sv-worse">
      <div class="sv-ph"><b>${t('Spots getting worse')}</b>${d.worse.length ? `<span class="sv-cnt num">${d.worse.length}</span>` : ''}</div>
      <div class="sv-worselist">${inner}</div>
    </div>`;
  }

  function diseasesPanel(d) {
    const total = d.diseases.reduce((a, x) => a + x.count, 0);
    const max = d.diseases.length ? d.diseases[0].count : 1;
    const inner = !d.diseases.length
      ? `<div class="sv-none good"><span class="i f">check_circle</span>${t('No diseases found')}</div>`
      : `<div class="sv-dislist">${d.diseases.map(x => `
          <div class="sv-disrow">
            <div class="sv-disinfo">
              <b>${esc(x.label)}</b>
              ${x.crop ? `<span class="sv-discrop">${esc(x.crop)}</span>` : ''}
              <span class="sv-disnum num">${esc(x.count === 1 ? t('1 photo') : t('{n} photos', { n: x.count }))}</span>
            </div>
            <i class="sv-disbar"><i style="width:${Math.max(4, Math.round(x.count * 100 / max))}%"></i></i>
          </div>`).join('')}</div>`;
    return `<div class="panel sv-dis">
      <div class="sv-ph"><b>${t('Diseases found')}</b>${total ? `<span class="sv-cnt num">${total}</span>` : ''}</div>
      ${inner}
    </div>`;
  }

  // ---------------------------------------------------------------- view
  function render(root) {
    main = root;
    const my = ++run;
    root.innerHTML = `<div class="sv-view">
      <div class="top">
        <div><h1>${t('Trends')}</h1><div class="meta sv-meta"></div></div>
        <div class="sp"></div>
      </div>
      <div class="sv-scroll sv-tbody"><div class="sv-loading"><span class="i sv-spin">progress_activity</span>${t('Checking leaves…')}</div></div>
    </div>`;

    (async () => {
      const all = Sessions.all();
      for (let i = 0; i < all.length; i++) {
        try { await analyseSession(all[i]); } catch (err) { console.warn('analyse failed', all[i].id, err); }
        if (my !== run) return;
        const ld = $('.sv-loading', root);
        if (ld) ld.lastChild.textContent = t('Checking leaves… {n} of {m} sessions', { n: i + 1, m: all.length });
      }
      if (my !== run) return;
      draw(root);
    })();
  }

  function draw(root) {
    const d = compute();
    $('.sv-meta', root).textContent = d.sessions.length
      ? `${fmtDayLong(d.sessions[0].start)} – ${fmtDayLong(d.sessions[d.sessions.length - 1].start)}` : '';
    const body = $('.sv-tbody', root);
    if (!d.sessions.length) {
      body.innerHTML = `<div class="sv-empty"><span class="i">monitoring</span><b>${t('No sessions yet')}</b>
        <span>${t('Run a mission with the rover, then get the new photos.')}</span></div>`;
      return;
    }
    body.innerHTML = `${kpis(d)}
      <div class="sv-mid">
        <div class="panel sv-chart">
          <div class="sv-ph"><b>${t('Per session')}</b>
            <span class="sv-legend"><span><i class="sv-lkey line"></i>${t('Leaf health')} <small>/ 100</small></span>
              <span><i class="sv-lkey bar"></i>${t('Soil moisture')} <small>%</small></span></span></div>
          <div class="sv-chartbox"></div>
          <div class="sv-dots"><span><i class="dot h-ok"></i>${t('Healthy')}</span><span><i class="dot h-mid"></i>${t('Check')}</span><span><i class="dot h-bad"></i>${t('Unhealthy')}</span></div>
        </div>
        ${worseList(d)}
      </div>
      ${diseasesPanel(d)}
      ${rowTable(d)}`;
    // Redraw the chart whenever its box changes width (it is drawn at real pixel width).
    // ResizeObserver also fires once right away, which does the first drawing.
    if (watcher) watcher.disconnect();
    let lastW = 0;
    watcher = new ResizeObserver(() => {
      const w = $('.sv-chartbox', root).clientWidth;
      if (w !== lastW) { lastW = w; drawChart(d); }
    });
    watcher.observe($('.sv-chartbox', root));
    body.onclick = e => {
      const b = e.target.closest('[data-pid]');
      if (b) Studio.go('sessions', { sid: b.dataset.sid, pid: b.dataset.pid });
    };
  }

  Studio.view('trends', {
    render,
    leave() {
      run++; main = null;
      if (watcher) watcher.disconnect();
      watcher = null;
    },
  });
})();
