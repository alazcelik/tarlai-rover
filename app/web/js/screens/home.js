// HOME screen: the rover on a dark "stage", its live status, three quick stats, the big
// Start/Watch mission button and the last mission. Looks like mock/home.html.
//
// render() builds the HTML once. update(state) runs ~5x a second and only changes text,
// widths and colours, so nothing flickers and taps are never lost.
(() => {
  let root = null;            // the screen's <div>, null while another screen is showing
  let readingSoil = false;    // true while the soil probe is busy (spinner instead of value)
  let lastMode = '';          // 'start' or 'watch' - which big button is showing now
  let analysedKey = '';       // which session (+ photo count) the tag counts belong to

  // A mission counts as "active" until it is done: the button then leads to the monitor.
  const ACTIVE = ['running', 'paused', 'stopped', 'returning'];
  const missionActive = st => !!(st && st.mission && ACTIVE.includes(st.mission.state));
  const roverState = () => (typeof Rover !== 'undefined' && Rover.get()) ? Rover.state : null;

  // The default name is translated; a name the user typed is shown as it is.
  function roverName() {
    const n = Settings.get('roverName') || 'Tarlabot V2';
    return n === 'Tarlabot V2' ? t(n) : n;
  }
  // Built-in names ("Tomato rows") are translated; names the user typed are shown as typed.
  function nameOf(n) { return lang() === 'tr' && I18N_TR[n] === undefined ? n : t(n); }

  // "just now" / "5 min ago" / "3 h ago" / "Sat 5 Dec"
  function ago(ms) {
    if (!ms) return '';
    const s = (Date.now() - ms) / 1000;
    if (s < 60) return t('just now');
    if (s < 3600) return t('{n} min ago', { n: Math.round(s / 60) });
    if (s < 86400) return t('{n} h ago', { n: Math.round(s / 3600) });
    return fmtDay(ms);
  }

  // Status line under the name + the colour of the little dot in front of it.
  function statusOf(st) {
    if (!st || !st.connected) return { text: t('Offline'), cls: 'off' };
    const m = st.mission;
    if (missionActive(st)) {
      if (m.state === 'running') return { text: t('On a mission · Row {n} of {m}', { n: m.row || 1, m: FIELD.ROWS }), cls: 'mission' };
      if (m.state === 'paused') return { text: t('Paused'), cls: 'paused' };
      if (m.state === 'returning') return { text: t('Coming back'), cls: 'returning' };
      return { text: t('Stopped'), cls: 'stopped' };
    }
    return { text: t('Online · Ready for a mission'), cls: '' };
  }

  function batteryColour(b) { return b > 40 ? 'var(--leaf)' : b >= 20 ? 'var(--amber)' : 'var(--stop)'; }
  function batteryIcon(b) {
    if (b == null) return 'battery_horiz_000';
    return b > 60 ? 'battery_horiz_075' : b > 25 ? 'battery_horiz_050' : 'battery_horiz_000';
  }
  function signalWord(s) { return s == null ? '—' : s >= 70 ? t('Good') : s >= 40 ? t('Fair') : t('Weak'); }

  // ---------------------------------------------------------------- render
  function render(el, params = {}) {
    if (gmap) { try { gmap.destroy(); } catch (e) {} }
    gmap = null; mapSid = undefined; mapPos = ''; mapAt = 0;
    root = el;
    lastMode = '';
    el.innerHTML = `
      <div class="home-wrap">
        <div class="stage">
          <div class="spot"></div><div class="floor"></div>
          <div class="top">
            <div class="brand"><img src="assets/tarlai-mark.svg" alt="">tarlAI</div>
            <button class="iconbtn" data-act="settings" aria-label="${esc(t('Settings'))}"><span class="i">settings</span></button>
          </div>
          <img class="hero" src="assets/rover_hero.png" alt="">
          <div class="title">
            <h1>${esc(roverName())}</h1>
            <p><span class="live"></span><span class="st"></span></p>
          </div>
          <div class="gps"><span class="i">satellite_alt</span><span class="gv"></span></div>
        </div>

        <div class="stats">
          <div class="stat bat">
            <div class="k"><span class="i bi">battery_horiz_075</span>${esc(t('Battery'))}</div>
            <div class="v num"></div><div class="bar"><i></i></div>
          </div>
          <button class="stat soil" data-act="soil" aria-label="${esc(t('Tap to read the soil'))}">
            <div class="k"><span class="i">water_drop</span>${esc(t('Soil'))}</div>
            <div class="v num"></div><div class="bar"><i style="background:var(--soil)"></i></div>
            <div class="cap"></div>
          </button>
          <div class="stat sig">
            <div class="k"><span class="i">wifi</span>${esc(t('Signal'))}</div>
            <div class="v"></div><div class="bar"><i style="background:var(--ink2)"></i></div>
          </div>
        </div>

        <div class="cta"><button class="btn primary" data-act="main"></button></div>
        <div class="lastbox"></div>
        ${moreHtml()}
      </div>`;

    // One click listener for the whole screen (event delegation).
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-act]');
      if (!b) return;
      const act = b.dataset.act;
      if (act === 'settings') App.go('settings');
      else if (act === 'soil') readSoil();
      else if (act === 'main') missionActive(roverState()) ? App.go('monitor') : openStartSheet();
      else if (act === 'last' || act === 'field') App.go('field', b.dataset.sid ? { sid: b.dataset.sid, pid: b.dataset.pid } : {});
      else if (act === 'photo') App.go('photo', { sid: b.dataset.sid, pid: b.dataset.pid });
      else if (act === 'photos') App.go('photos', b.dataset.sid ? { sid: b.dataset.sid } : {});
    });
    // The map card is a <div role=button> (a real <button> can't hold the map's own elements): Enter opens it too.
    el.addEventListener('keydown', e => {
      if (e.key === 'Enter' && e.target.matches('[role=button][data-act]')) e.target.click();
    });

    renderLast();
    renderMore();
    const st = roverState();
    if (st) update(st);
    if (params && params.start && !missionActive(st)) {
      setTimeout(() => { if (root) openStartSheet(); }, 40);
    }
  }

  // ---------------------------------------------------------------- live values
  function update(st) {
    if (!root || !root.isConnected) return;
    const s = statusOf(st);
    const live = $('.live', root);
    live.className = 'live' + (s.cls ? ' ' + s.cls : '');
    setText($('.title .st', root), s.text);

    // GPS chip: the real rover has no GPS yet (gps = null).
    const gps = $('.gps', root);
    gps.classList.toggle('none', st.gps == null);
    $('.gps .i', root).textContent = st.gps == null ? 'location_off' : 'satellite_alt';
    setText($('.gv', root), st.gps == null ? t('No GPS') : t('GPS · {n}', { n: st.gps }));

    // Battery
    const b = st.battery == null ? null : Math.round(st.battery);
    setHtml($('.bat .v', root), pctHtml(b));
    const bb = $('.bat .bar i', root);
    bb.style.width = (b ?? 0) + '%';
    bb.style.background = b == null ? 'transparent' : batteryColour(b);
    setText($('.bat .bi', root), batteryIcon(b));

    // Soil (last reading). While the probe is busy the value shows a spinner instead.
    if (!readingSoil) setHtml($('.soil .v', root), pctHtml(st.soil == null ? null : Math.round(st.soil)));
    $('.soil .v', root).classList.toggle('reading', readingSoil);
    $('.soil .bar i', root).style.width = (st.soil ?? 0) + '%';
    setHtml($('.soil .cap', root), readingSoil ? '' : st.soilAt && st.soil != null
      ? esc(ago(st.soilAt)) : `<span class="i">touch_app</span>${esc(t('Tap to read'))}`);

    // Signal
    setText($('.sig .v', root), signalWord(st.signal));
    $('.sig .bar i', root).style.width = (st.signal == null ? 0 : Math.round(st.signal)) + '%';

    // Big button: rebuilt only when it has to change between Start and Watch.
    const mode = missionActive(st) ? 'watch' : 'start';
    if (mode !== lastMode) {
      lastMode = mode;
      $('[data-act=main]', root).innerHTML = mode === 'watch'
        ? `<span class="i f">near_me</span>${esc(t('Watch mission'))}`
        : `<span class="i f">play_arrow</span>${esc(t('Start mission'))}`;
      renderLast();     // the "running" tag on the card follows the mission
      renderMore();
    }
    updateMore(st);
  }
  // Only touch the page when the text really changed (cheaper, and keeps text selection calm).
  function setText(n, v) { if (n && n.textContent !== v) n.textContent = v; }
  function setHtml(n, v) { if (n && n._h !== v) { n.innerHTML = v; n._h = v; } }

  // ---------------------------------------------------------------- soil reading
  async function readSoil() {
    if (readingSoil) return;
    const st = roverState();
    if (!st || !st.connected) { App.toast(t('The rover is offline'), { icon: 'wifi_off', kind: 'warn' }); return; }
    readingSoil = true;
    setHtml($('.soil .v', root), `<span class="spin"></span>${esc(t('Reading…'))}`);
    update(st);
    try {
      const v = await Rover.get().readSoil();
      App.toast(t('Soil moisture: {v}', { v: Math.round(v) }), { icon: 'water_drop', kind: 'ok' });
    } catch (e) {
      App.toast(t("Couldn't read the soil sensor"), { icon: 'error', kind: 'bad' });
    }
    readingSoil = false;
    const sv = root && $('.soil .v', root);
    if (sv) sv._h = null;          // force the value to be drawn again
    if (roverState()) update(roverState());
  }

  // ---------------------------------------------------------------- last mission card
  function renderLast() {
    if (!root) return;
    const box = $('.lastbox', root);
    const s = Sessions.latest();
    if (!s) {
      box.innerHTML = `<div class="empty"><div class="ico"><span class="i">route</span></div>
        <div><b>${esc(t('No missions yet'))}</b><span class="t">${esc(t('Start your first mission and the rover will photograph every plant on its way.'))}</span></div></div>`;
      return;
    }
    const n = s.photos.length;
    const end = s.end || Date.now();
    const meta = [fmtDay(s.start), fmtMin(end - s.start), n === 1 ? t('1 photo') : t('{n} photos', { n })].join(' · ');
    let map = '<span class="i">photo_library</span>';
    if (!s.noMap && typeof FieldMap !== 'undefined') {
      try { map = FieldMap.svg(s, { orient: 'portrait', compact: true }); } catch (e) { console.warn(e); }
    }
    const running = s.status === 'running' && missionActive(roverState());
    const key = s.id + ':' + n;
    if (analysedKey === key && s.photos.some(p => p.score === undefined)) analysedKey = '';
    let flags;
    if (running) flags = `<span class="tag run"><span class="dot h-ok"></span>${esc(t('In progress'))}</span>`;
    else if (!n) flags = `<span class="tag wait">${esc(t('No photos'))}</span>`;
    else if (analysedKey === key) {
      const ss = sessionStats(s);
      const check = ss.mid + ss.bad;
      const dis = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(s.photos) : [];
      const totalSick = dis.reduce((a, d) => a + d.count, 0);
      flags = `<span class="tag ok"><span class="dot h-ok"></span>${esc(t('{n} healthy', { n: ss.ok }))}</span>` +
        (check ? `<span class="tag mid"><span class="dot h-mid"></span>${esc(t('{n} check', { n: check }))}</span>` : '') +
        (dis.length ? `<span class="tag sick"><span class="i">coronavirus</span>${esc(dis.length === 1 ? `${dis[0].label} (${dis[0].count})` : t('{n} diseased', { n: totalSick }))}</span>` : '');
    } else {
      flags = `<span class="tag wait"><span class="spin"></span>${esc(t('Checking leaves…'))}</span>`;
      // Leaf colours are worked out from the pictures, which takes a moment: draw again when done.
      analyseSession(s).then(() => { analysedKey = key; if (root && root.isConnected) renderLast(); })
        .catch(e => console.warn(e));
    }
    box.innerHTML = `
      <button class="card last" data-act="last" data-sid="${esc(s.id)}">
        <div class="mini">${map}</div>
        <div class="body">
          <h3>${esc(nameOf(s.name))}</h3>
          <div class="meta">${esc(meta)}</div>
          <div class="flags">${flags}</div>
        </div>
        <span class="i chev">chevron_right</span>
      </button>`;
  }
  // A new photo or a new mission changes the card. Subscribed once, works only while home is showing.
  Sessions.on(() => { if (root && root.isConnected) { renderLast(); renderMore(); } });

  // ================================================================ the dashboard below the button
  // Everything under the "last mission" card: a tip, plants to check, the GPS map, a health chart,
  // the rover's parts and earlier missions. Built from the saved missions (Sessions) and Rover.state.
  let gmap = null;            // GpsMap instance (js/gpsmap.js) or null when the simple FieldMap picture is used
  let mapSid = undefined;     // which mission the map shows (undefined = map not drawn yet)
  let mapAt = 0;              // last time the map was redrawn (it moves at most once a second)
  let mapPos = '';            // rover position the fallback picture was drawn with
  let doneKey = '';           // missions + photo counts whose leaf scores are all worked out
  let busyKey = '';           // ... the ones being worked out right now

  // Short label above each section, like the Settings screen.
  const sec = (label, more) => `<div class="hsec"><span>${esc(label)}</span>${more || ''}</div>`;
  const seeAll = sid => `<button class="see" data-act="photos"${sid ? ` data-sid="${esc(sid)}"` : ''}>${esc(t('See all'))}<span class="i">chevron_right</span></button>`;

  // The rover tiles never change shape, only their text: built once here, filled in by updateMore().
  const TILES = [
    ['camera', 'photo_camera', 'Camera'],
    ['soil', 'water_drop', 'Soil sensor'],
    ['gps', 'satellite_alt', 'GPS'],
    ['motor', 'settings_input_component', 'Motors'],
    ['store', 'photo_library', 'Storage'],
    ['soft', 'memory', 'Software'],
  ];
  function moreHtml() {
    return `
      <div class="tipbox"></div>
      <div class="attnbox"></div>
      ${sec(t('Field location'))}
      <div class="card geo" role="button" tabindex="0" data-act="field">
        <div class="gmap"></div>
        <div class="geo-row">
          <span class="gi"><span class="i f">location_on</span></span>
          <div class="gt"><b class="ll num"></b><small class="gs"></small></div>
          <span class="i chev">chevron_right</span>
        </div>
      </div>
      ${sec(t('Field health over time'))}
      <div class="card health"></div>
      ${sec(t('Rover status'))}
      <div class="tiles">${TILES.map(([k, ic, name]) => `
        <div class="tile" data-k="${k}">
          <div class="th"><span class="ti"><span class="i">${ic}</span></span><span class="tdot"></span></div>
          <div class="tn">${esc(t(name))}</div>
          <div class="tv"></div>
          <div class="ts"></div>
        </div>`).join('')}
      </div>
      <div class="missbox"></div>`;
  }

  // All missions with their photo counts: changes when a photo or a mission is added or deleted.
  // Tip, plants to check and the chart use finished missions: a running one has only a few photos yet.
  const finished = () => Sessions.all().filter(x => x.status !== 'running' && x.photos.length);
  const sessionsKey = () => Sessions.all().map(s => s.id + ':' + s.photos.length).join('|');
  const scored = () => doneKey === sessionsKey() && !Sessions.all().some(s => s.photos.some(p => p.score === undefined));
  // Leaf scores come from the pictures, which takes a moment the first time (later it is cached).
  function scoreAll() {
    const key = sessionsKey();
    if (doneKey === key && scored()) return;
    if (busyKey === key) return;
    busyKey = key;
    (async () => { for (const s of Sessions.all()) await analyseSession(s); })()
      .then(() => { if (busyKey === key) { doneKey = key; busyKey = ''; } if (root && root.isConnected) renderMore(); })
      .catch(e => { busyKey = ''; console.warn(e); });
  }

  function renderMore() {
    if (!root || !$('.tipbox', root)) return;
    if (!scored()) scoreAll();
    renderTip();
    renderAttention();
    renderHealth();
    renderMissions();
    renderMap(true);
  }

  // ---- tip: one plain sentence about what to do next, from the newest scored mission
  function renderTip() {
    const box = $('.tipbox', root);
    const s = finished()[0];
    if (!s || !scored()) { setHtml(box, ''); return; }
    const ss = sessionStats(s);
    const dis = typeof AI !== 'undefined' && AI.diseaseCounts ? AI.diseaseCounts(s.photos) : [];
    let icon = 'eco', cls = 'ok', text, pid = '';
    if (dis.length) {
      const top = dis[0];
      const match = s.photos.find(p => typeof AI !== 'undefined' && AI.sick(p.ai) && p.ai.key === top.key);
      icon = 'coronavirus'; cls = 'bad';
      if (match) pid = match.id;
      text = match && match.row
        ? t('{name} found in row {r}. Have a closer look at those leaves.', { name: top.label, r: match.row })
        : t('{name} found in {n} photos. Have a closer look at those leaves.', { name: top.label, n: top.count });
    } else if (ss.driest && ss.driest.soil < 30) {
      icon = 'water_drop'; cls = 'soil'; pid = ss.driest.id;
      text = t('Soil in row {r} is dry ({v}). Water it before the next mission.', { r: ss.driest.row, v: pct(ss.driest.soil) });
    } else if (ss.bad) {
      icon = 'search'; cls = 'warn';
      text = ss.bad === 1 ? t('1 plant looks sick. Have a closer look at it.') : t('{n} plants look sick. Have a closer look at them.', { n: ss.bad });
    } else {
      text = t('Your plants look good. Run another mission in a few days to follow them.');
    }
    setHtml(box, `
      <button class="card tip ${cls}" data-act="field" data-sid="${esc(s.id)}"${pid ? ` data-pid="${esc(pid)}"` : ''}>
        <span class="tipi"><span class="i f">${icon}</span></span>
        <span class="tt"><b>${esc(t('Tip'))}</b>${esc(text)}</span>
        <span class="i chev">chevron_right</span>
      </button>`);
  }

  // ---- plants that need a look, from the newest mission with photos (swipe sideways)
  function renderAttention() {
    const box = $('.attnbox', root);
    const s = finished()[0];
    if (!s) { setHtml(box, ''); return; }
    let body;
    if (!scored()) {
      body = `<div class="card note"><span class="spin"></span>${esc(t('Checking leaves…'))}</div>`;
    } else {
      const list = s.photos.filter(p => p.cls === 'mid' || p.cls === 'bad').sort((a, b) => a.score - b.score).slice(0, 10);
      body = !list.length
        ? `<div class="card note good"><span class="i f">check_circle</span>${esc(t('All plants look healthy'))}</div>`
        : `<div class="attn">${list.map(p => {
            const name = p.ai && typeof AI !== 'undefined' && AI.label ? AI.label(p.ai) : t('Check this plant');
            return `<button class="plant" data-act="photo" data-sid="${esc(s.id)}" data-pid="${esc(p.id)}">
              <span class="ph"><img src="${Photos.thumb(p)}" alt=""><span class="sc num"><i class="dot h-${p.cls}"></i>${p.score}</span></span>
              <b>${esc(name)}</b>
              <small>${esc(t('Row {n}', { n: p.row }))} · ${esc(fmtTime(p.t))}</small>
            </button>`;
          }).join('')}</div>`;
    }
    setHtml(box, sec(t('Needs attention'), seeAll(s.id)) + body);
  }

  // ---- chart: average leaf health (line) and soil moisture (bars) for each mission, oldest on the left
  function renderHealth() {
    const box = $('.health', root);
    if (!scored()) { setHtml(box, `<div class="note"><span class="spin"></span>${esc(t('Checking leaves…'))}</div>`); return; }
    const rows = finished().map(s => ({ s, st: sessionStats(s) })).filter(r => r.st.avg != null).slice(0, 6).reverse();
    if (!rows.length) { setHtml(box, `<div class="note">${esc(t('Finish a mission to see how your field changes.'))}</div>`); return; }
    const last = rows[rows.length - 1].st, prev = rows.length > 1 ? rows[rows.length - 2].st : null;
    const diff = prev ? last.avg - prev.avg : null;
    let chip = '';
    if (diff != null) {
      const up = diff >= 0;
      chip = `<span class="delta ${diff > 0 ? 'up' : diff < 0 ? 'down' : ''}"><span class="i">${diff > 0 ? 'trending_up' : diff < 0 ? 'trending_down' : 'trending_flat'}</span>${
        esc(t(up ? '+{n} since last mission' : '{n} since last mission', { n: diff }))}</span>`;
    }
    // Drawn by hand in a 320 x 132 box; the SVG scales to the card width.
    const W = 320, X0 = 6, X1 = 314, Y0 = 12, Y1 = 98, n = rows.length, cw = (X1 - X0) / n;
    const cx = i => X0 + (i + .5) * cw, y = v => Y1 - (v / 100) * (Y1 - Y0);
    const bw = Math.min(22, cw * .42);
    const day = ms => new Date(ms).toLocaleDateString(lang() === 'tr' ? 'tr-TR' : 'en-GB', { day: 'numeric', month: 'short' });
    let g = `<line class="gl" x1="${X0}" x2="${X1}" y1="${y(50)}" y2="${y(50)}"/><line class="gl" x1="${X0}" x2="${X1}" y1="${y(100)}" y2="${y(100)}"/>`;
    rows.forEach((r, i) => {
      const v = r.st.soilAvg ?? 0;
      g += `<rect class="sb" x="${(cx(i) - bw / 2).toFixed(1)}" y="${y(v).toFixed(1)}" width="${bw.toFixed(1)}" height="${(Y1 - y(v)).toFixed(1)}" rx="5"/>`;
      g += `<text class="xl${i === n - 1 ? ' on' : ''}" x="${cx(i).toFixed(1)}" y="122" text-anchor="middle">${esc(day(r.s.start))}</text>`;
    });
    const pts = rows.map((r, i) => [cx(i).toFixed(1), y(r.st.avg).toFixed(1)]);
    if (n > 1) {
      g += `<path class="ha" d="M${pts[0][0]} ${Y1} L${pts.map(p => p.join(' ')).join(' L')} L${pts[n - 1][0]} ${Y1}Z"/>`;
      g += `<path class="hl" d="M${pts.map(p => p.join(' ')).join(' L')}"/>`;
    }
    pts.forEach((p, i) => { g += `<circle class="hd${i === n - 1 ? ' on' : ''}" cx="${p[0]}" cy="${p[1]}" r="${i === n - 1 ? 5 : 3.5}"/>`; });
    const lp = pts[n - 1];
    g += `<text class="vl" x="${Math.min(+lp[0], W - 14)}" y="${+lp[1] - 10}" text-anchor="middle">${last.avg}</text>`;
    setHtml(box, `
      <div class="hh">
        <div><div class="big num">${last.avg}<small>/100</small></div><div class="cap">${esc(t('Average leaf health, last mission'))}</div></div>
        ${chip}
      </div>
      <svg class="chart" viewBox="0 0 ${W} 132" width="100%" preserveAspectRatio="xMidYMid meet">${g}</svg>
      <div class="lg"><span><i class="ln"></i>${esc(t('Leaf health'))}</span><span><i class="br"></i>${esc(t('Soil moisture'))}</span></div>`);
  }

  // ---- earlier missions (the newest one already has its own big card above)
  function renderMissions() {
    const box = $('.missbox', root);
    const list = Sessions.all().slice(1, 5);
    if (!list.length) { setHtml(box, ''); return; }
    const ok = scored();
    const items = list.map(s => {
      const n = s.photos.length;
      let map = '<span class="i">photo_library</span>';
      if (!s.noMap && typeof FieldMap !== 'undefined') {
        try { map = FieldMap.svg(s, { orient: 'portrait', compact: true }); } catch (e) { console.warn(e); }
      }
      let flags = '';
      if (ok && n) {
        const ss = sessionStats(s), check = ss.mid + ss.bad;
        flags = `<span class="tag ok"><span class="dot h-ok"></span>${esc(t('{n} healthy', { n: ss.ok }))}</span>` +
          (check ? `<span class="tag mid"><span class="dot h-mid"></span>${esc(t('{n} check', { n: check }))}</span>` : '');
      }
      return `<button class="mrow" data-act="last" data-sid="${esc(s.id)}">
        <span class="mm">${map}</span>
        <span class="mb"><b>${esc(nameOf(s.name))}</b>
          <small>${esc([fmtDay(s.start), n === 1 ? t('1 photo') : t('{n} photos', { n })].join(' · '))}</small>
          <span class="flags">${flags}</span></span>
        <span class="i chev">chevron_right</span>
      </button>`;
    }).join('');
    setHtml(box, sec(t('Earlier missions'), seeAll()) + `<div class="card list">${items}</div>`);
  }

  // ---- GPS map. Uses js/gpsmap.js (real map tiles) when it is there, else the drawn field picture.
  // During a mission it shows that mission; otherwise the newest mission that has positions.
  function mapSession(st) {
    if (missionActive(st)) { const s = Sessions.get(st.mission.sid); if (s) return s; }
    return Sessions.all().find(s => !s.noMap) || null;
  }
  function renderMap(force) {
    const box = root && $('.gmap', root);
    if (!box) return;
    const st = roverState();
    const s = mapSession(st);
    const sid = s ? s.id : null;
    const live = !!(s && missionActive(st) && st.mission.sid === s.id);
    if (typeof GpsMap !== 'undefined' && GpsMap.mount) {
      if (sid === mapSid && gmap) { if (force !== true) gmap.update(); return; }
      if (gmap) { try { gmap.destroy(); } catch (e) {} }
      box.innerHTML = '';
      mapSid = sid;
      try { gmap = GpsMap.mount(box, { session: s, live: true, interactive: false, height: 200 }); return; }
      catch (e) { console.warn('GpsMap', e); gmap = null; }
    }
    // Fallback picture: redrawn only when the mission or the rover's place changed.
    const pos = st ? st.pos : null;
    const pk = sid + ':' + live + ':' + (pos ? pos.x.toFixed(1) + ',' + pos.y.toFixed(1) + ',' + (pos.heading || 0).toFixed(1) : '') +
      ':' + (s ? s.photos.length : 0) + ':' + scored();
    if (pk === mapPos && sid === mapSid) return;
    mapPos = pk; mapSid = sid;
    const sess = s || { id: 'none', name: '', photos: [], start: Date.now() };
    try { box.innerHTML = FieldMap.svg(sess, { orient: 'landscape', live, rover: pos ? { x: pos.x, y: pos.y, heading: pos.heading || 0 } : undefined }); }
    catch (e) { console.warn(e); box.innerHTML = ''; }
  }

  // Degrees with the decimal mark of the language ("37,94215" in Turkish).
  const deg = v => { const s = Math.abs(v).toFixed(5); return lang() === 'tr' ? s.replace('.', ',') : s; };

  // ~5x a second: only text that changed is touched; the map moves at most once a second.
  function updateMore(st) {
    if (!$('.tiles', root)) return;
    const now = Date.now();
    if (now - mapAt >= 1000) { mapAt = now; renderMap(); }

    // Coordinates of the rover (demo: worked out from its place in the field).
    const p = st.pos || FIELD.start;
    const [la, lo] = FIELD_GEO.toLatLon(p.x, p.y);
    setText($('.geo .ll', root), t(la >= 0 ? '{lat}° N' : '{lat}° S', { lat: deg(la) }) + ', ' + t(lo >= 0 ? '{lon}° E' : '{lon}° W', { lon: deg(lo) }));
    const acc = st.gps ? (10.8 / st.gps).toFixed(1) : null;     // more satellites -> smaller error
    setText($('.geo .gs', root), !st.connected ? t('Rover offline · last known place')
      : st.gps == null ? t('No GPS on this rover yet · field position')
      : t('GPS {n} satellites · ±{m} m', { n: st.gps, m: lang() === 'tr' ? acc.replace('.', ',') : acc }));

    // Rover tiles: [value, small text, 'ok'|'warn'|'off']
    const on = st.connected;
    const m = st.mission, active = missionActive(st);
    const cal = Settings.get('soilCalibrated');
    const photos = Sessions.all().reduce((a, s) => a + s.photos.length, 0);
    const tiles = {
      camera: on ? (st.camera ? [t('Working'), 'Pi Camera V2', 'ok'] : [t('Off'), 'Pi Camera V2', 'warn']) : ['—', 'Pi Camera V2', 'off'],
      soil: [cal ? t('Calibrated') : t('Not calibrated'), cal ? fmtDay(cal) : t('Calibrate in Settings'), cal ? (on ? 'ok' : 'off') : 'warn'],
      gps: !on ? ['—', t('No signal'), 'off'] : st.gps == null ? [t('No GPS'), t('Not fitted yet'), 'warn']
        : [t('Fix'), t('{n} satellites', { n: st.gps }), 'ok'],
      motor: !on ? ['—', t('Speed cap {v}', { v: pct(70) }), 'off']
        : active && m.state === 'running' ? [t('Driving'), t('Row {n}', { n: m.row || 1 }), 'ok']
        : active && m.state === 'returning' ? [t('Coming back'), t('{n} m to go', { n: Math.round(m.homeLeft || 0) }), 'ok']
        : [t('Ready'), t('Speed cap {v}', { v: pct(70) }), 'ok'],
      store: [photos === 1 ? t('1 photo') : t('{n} photos', { n: photos }), t('{n} missions', { n: Sessions.all().length }), 'ok'],
      soft: ['0.1.0', on ? (st.kind === 'demo' ? t('Demo rover') : t('Real rover')) : t('App version'), on ? 'ok' : 'off'],
    };
    for (const k in tiles) {
      const el = $(`.tile[data-k="${k}"]`, root);
      const [v, sub, c] = tiles[k];
      setText($('.tv', el), v);
      setText($('.ts', el), sub);
      if (el.dataset.c !== c) { el.dataset.c = c; }
    }
  }

  // ---------------------------------------------------------------- start mission sheet
  function defaultName() {
    const s = Sessions.latest();
    if (s && s.name && s.name !== 'From rover') return nameOf(s.name);
    return t('Mission {n}', { n: Sessions.all().length + 1 });
  }
  // Rough time: driving at 0.3 m/s plus 6 s at every stop (the demo runs faster on purpose).
  function estimateMs() {
    const every = Settings.get('photoEvery') || 3;
    const stops = Math.floor(FIELD.length / every);
    let sec = FIELD.length / 0.3 + stops * 6;
    if (roverState() && roverState().kind === 'demo') sec /= (Settings.get('demoSpeed') || 1);
    return sec * 1000;
  }

  function openStartSheet() {
    const st = roverState();
    if (!st || !st.connected) { App.toast(t('The rover is offline'), { icon: 'wifi_off', kind: 'warn' }); return; }
    const every = Settings.get('photoEvery');
    const rows = [
      ['photo_camera', t('Photo every'), t('{n} m', { n: every })],
      ['water_drop', t('Soil reading'), Settings.get('soilEvery') === 'stop' ? t('At every stop') : t('At every other stop')],
      ['battery_horiz_050', t('Come back at battery'), pct(Settings.get('returnAt'))],
      ['route', t('Route'), t('{n} m · {r} rows', { n: Math.round(FIELD.length), r: FIELD.ROWS })],
      ['schedule', t('Takes about'), fmtMin(estimateMs())],
    ];
    const sh = App.sheet(`
      <div class="home-sheet">
        <h2>${esc(t('Start a mission'))}</h2>
        <div class="sub">${esc(t('The rover drives every row, stops to take photos and read the soil, then comes back.'))}</div>
        <label class="lbl" for="home-mname">${esc(t('Mission name'))}</label>
        <input id="home-mname" maxlength="40" autocomplete="off" value="${esc(defaultName())}">
        <div class="rows">${rows.map(r => `<div class="row"><span class="i">${r[0]}</span><span class="k">${esc(r[1])}</span><span class="v">${esc(r[2])}</span></div>`).join('')}</div>
        <button class="edit" data-act="edit"><span class="i">tune</span>${esc(t('Edit in Settings'))}</button>
        <button class="btn primary" data-act="go"><span class="i f">play_arrow</span>${esc(t('Start now'))}</button>
      </div>`);
    const input = $('#home-mname', sh);
    const go = () => {
      const name = input.value.trim() || defaultName();
      const r = Rover.get().startMission(name);
      if (r && r.ok) { App.closeSheet(); App.go('monitor'); }
      else if (r && r.error === 'no-missions') { App.closeSheet(); setTimeout(openNoMissionsSheet, 50); }
      else { App.closeSheet(); App.toast(t('The rover is offline'), { icon: 'wifi_off', kind: 'warn' }); }
    };
    sh.addEventListener('click', e => {
      const b = e.target.closest('[data-act]');
      if (!b) return;
      if (b.dataset.act === 'edit') { App.closeSheet(); App.go('settings'); }
      else if (b.dataset.act === 'go') go();
    });
    input.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); go(); } });
  }

  // Shown when a real rover is connected: its Pi program has no self-driving yet.
  function openNoMissionsSheet() {
    const sh = App.sheet(`
      <div class="home-sheet">
        <div class="big-ico"><span class="i">route</span></div>
        <h2>${esc(t("Missions aren't ready yet"))}</h2>
        <p class="txt">${esc(t("This rover's software can't drive missions yet. It needs GPS and self-driving on the rover."))}</p>
        <ul class="txt">
          <li>${esc(t('You can still see the field map and take photos on the Monitor screen.'))}</li>
          <li>${esc(t('Tap Soil on this screen to take a soil reading.'))}</li>
        </ul>
        <button class="btn dark" data-act="ok">${esc(t('OK'))}</button>
      </div>`);
    sh.addEventListener('click', e => { if (e.target.closest('[data-act=ok]')) App.closeSheet(); });
  }

  App.screen('home', {
    nav: 'home',
    bars: { color: '#14231A', dark: false },
    landscape: false,
    render,
    update,
    leave() { if (gmap) { try { gmap.destroy(); } catch (e) {} } gmap = null; mapSid = undefined; root = null; },
  });
})();
