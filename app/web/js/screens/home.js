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
  function render(el) {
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
        ? `<span class="i f">videocam</span>${esc(t('Watch mission'))}`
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
    let flags;
    if (running) flags = `<span class="tag run"><span class="dot h-ok"></span>${esc(t('In progress'))}</span>`;
    else if (!n) flags = `<span class="tag wait">${esc(t('No photos'))}</span>`;
    else if (analysedKey === key) {
      const ss = sessionStats(s);
      const check = ss.mid + ss.bad;
      flags = `<span class="tag ok"><span class="dot h-ok"></span>${esc(t('{n} healthy', { n: ss.ok }))}</span>` +
        (check ? `<span class="tag mid"><span class="dot h-mid"></span>${esc(t('{n} check', { n: check }))}</span>` : '');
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
          <li>${esc(t('You can still watch the camera and move it on the Monitor screen.'))}</li>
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
    leave() { if (gmap) { try { gmap.destroy(); } catch (e) {} } gmap = null; mapSid = null; root = null; },
  });
})();
