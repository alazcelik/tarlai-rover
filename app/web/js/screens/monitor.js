// MONITOR: live mission GPS map screen.
// Full-bleed interactive GpsMap with floating status chips, coordinates, mission progress card,
// pause/resume/return/start controls and emergency STOP. Built in the original tarlAI UI style.
(() => {
  let root = null, gmap = null, offs = [], toastTimer = 0, lastMapAt = 0, mapSid = undefined, ctrlKey = '', lastPosKey = '', snapping = false;

  // Elapsed time as 12:41 (or 1:02:41 after an hour).
  function clock(ms) {
    const s = Math.max(0, Math.floor(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, ss = s % 60;
    const two = n => String(n).padStart(2, '0');
    return h ? h + ':' + two(m) + ':' + two(ss) : two(m) + ':' + two(ss);
  }
  function batteryIcon(b) {
    if (b == null) return 'battery_unknown';
    return b > 87 ? 'battery_horiz_100' : b > 62 ? 'battery_horiz_075' : b > 37 ? 'battery_horiz_050' : b > 12 ? 'battery_horiz_000' : 'battery_alert';
  }
  function signalWord(sig) {
    if (sig == null) return ['wifi_off', t('No signal')];
    return sig >= 70 ? ['wifi', t('Good')] : sig >= 40 ? ['wifi_2_bar', t('OK')] : ['wifi_1_bar', t('Weak')];
  }
  // Drive time at 0.3 m/s + 6 s per stop still to come, faster in a sped-up demo.
  function secondsLeft(m) {
    const L = FIELD.length, every = m.every || 3;
    const stops = m.nextStop <= L ? Math.floor((L - m.nextStop) / every) + 1 : 0;
    let s = (L - m.d) / 0.3 + stops * 6 + (m.stopLeft || 0);
    if (Rover.state.kind === 'demo') s /= (Settings.get('demoSpeed') || 1);
    return s;
  }
  function minutesText(sec) {
    return sec < 60 ? t('less than a minute left') : t('about {n} min left', { n: Math.round(sec / 60) });
  }
  const set = (sel, html) => { const el = $(sel, root); if (el && el.innerHTML !== html) el.innerHTML = html; };
  const show = (sel, on) => { const el = $(sel, root); if (el) el.hidden = !on; };

  function calcPadding() {
    if (!root) return { top: 108, right: 62, bottom: 230, left: 20 };
    const stage = $('.map-stage', root);
    const topEl = $('.topbar', root);
    const dockEl = $('.dock', root);
    if (!stage) return { top: 108, right: 62, bottom: 230, left: 20 };
    const sr = stage.getBoundingClientRect();
    const tr = topEl ? topEl.getBoundingClientRect() : null;
    const dr = dockEl ? dockEl.getBoundingClientRect() : null;
    let top = tr && sr.height ? (tr.bottom - sr.top + 14) : 108;
    let bottom = dr && sr.height ? (sr.bottom - dr.top + 14) : 230;
    top = clamp(Math.round(top), 64, Math.max(80, Math.round(sr.height * 0.38)));
    bottom = clamp(Math.round(bottom), 110, Math.max(120, Math.round(sr.height * 0.52)));
    if (sr.height && top + bottom > sr.height - 60) {
      const avail = Math.max(80, sr.height - 60);
      const scale = avail / (top + bottom);
      top = Math.round(top * scale);
      bottom = Math.round(bottom * scale);
    }
    return { top, right: 64, bottom, left: 20 };
  }

  function syncTopOffset() {
    if (!root) return;
    const stage = $('.map-stage', root);
    const topEl = $('.topbar', root);
    const stopEl = $('.stop', root);
    const dockEl = $('.dock', root);
    if (!stage) return;
    const sr = stage.getBoundingClientRect();
    const b1 = topEl ? topEl.getBoundingClientRect().bottom : 0;
    const b2 = stopEl ? stopEl.getBoundingClientRect().bottom : 0;
    const topPx = Math.max(60, Math.round(Math.max(b1, b2) - sr.top + 10));
    root.style.setProperty('--mon-top', topPx + 'px');
    if (dockEl && sr.height) {
      const botPx = clamp(Math.round(sr.bottom - dockEl.getBoundingClientRect().top + 6), 12, Math.max(12, Math.round(sr.height - topPx - 60)));
      root.style.setProperty('--mon-bot', botPx + 'px');
    }
  }

  function currentSession(st) {
    const m = st && st.mission;
    return m ? (Sessions.get(m.sid) || null) : null;
  }

  function mountMap(st) {
    const stage = $('.map-stage', root);
    if (!stage) return;
    const s = currentSession(st);
    mapSid = s ? s.id : null;
    if (typeof GpsMap !== 'undefined' && GpsMap.mount) {
      try {
        gmap = GpsMap.mount(stage, {
          session: s,
          live: true,
          interactive: true,
          followBtn: true,
          coords: false,
          fitPadding: calcPadding(),
          onPin: p => {
            const m = Rover.state.mission;
            if (m) App.go('photo', { sid: m.sid, pid: p.id });
          },
        });
        return;
      } catch (e) {
        console.warn('GpsMap', e);
        gmap = null;
      }
    }
    drawFallbackMap(s, st);
  }

  function drawFallbackMap(s, st) {
    const stage = $('.map-stage', root);
    if (!stage || typeof FieldMap === 'undefined') return;
    const sess = s || { id: 'none', name: '', photos: [], start: Date.now() };
    const pos = st && st.pos ? { x: st.pos.x, y: st.pos.y, heading: st.pos.heading || 0 } : undefined;
    stage.innerHTML = `<div class="fallback-map">${FieldMap.svg(sess, { orient: 'landscape', live: true, mode: 'leaf', slice: false, rover: pos })}</div>`;
  }

  // ---- the skeleton ---------------------------------------------------------------------------------
  function render(el) {
    root = el;
    clearTimeout(toastTimer); toastTimer = 0;
    ctrlKey = ''; mapSid = undefined; lastMapAt = 0; lastPosKey = ''; snapping = false;
    if (gmap) { try { gmap.destroy(); } catch (_) {} gmap = null; }

    el.innerHTML = `
      <div class="map-stage"></div>

      <div class="topbar">
        <button class="round surface" data-act="back" aria-label="${esc(t('Back'))}"><span class="i">arrow_back</span></button>
        <div class="auto surface" hidden><span class="tag"><i></i>${esc(t('AUTO'))}</span><b class="name"></b><span class="el num"></span></div>
        <div class="chips">
          <div class="mini surface"><span class="i bat-i">battery_horiz_075</span><span class="num bat"></span></div>
          <div class="mini surface"><span class="i">satellite_alt</span><span class="gps num"></span></div>
          <div class="mini surface"><span class="i sig-i">wifi</span><span class="sig"></span></div>
        </div>
      </div>

      <button class="stop" data-act="stop"><span class="i f">pan_tool</span>${esc(t('STOP'))}</button>
      <button class="toast" hidden></button>

      <div class="dock">
        <div class="dock-top">
          <div class="coord surface num"><span class="i">location_on</span><span class="coord-txt"></span></div>
          <button class="open-field surface" data-act="field" hidden><span class="i">open_in_full</span><span>${esc(t('Open map'))}</span></button>
        </div>
        <div class="mission surface">
          <div class="k"></div>
          <div class="t"></div>
          <div class="prog"><i></i></div>
          <div class="row"><span class="num done"></span><span class="num left"></span></div>
          <div class="next"><span class="i nx-i">photo_camera</span><span class="nx"></span></div>
        </div>
        <div class="ctrl"></div>
      </div>`;

    el.addEventListener('click', onClick);
    offs.push(Rover.on('photo', onPhoto));
    offs.push(Rover.on('mission', () => { lastMapAt = 0; if (root) update(Rover.state); }));
    App.android?.keepAwake(true);     // the screen must stay on while you watch the rover

    mountMap(Rover.state);
    update(Rover.state);
    requestAnimationFrame(() => {
      if (!root) return;
      syncTopOffset();
      if (gmap && gmap.setFitPadding) gmap.setFitPadding(calcPadding());
    });
  }

  async function snapPhoto() {
    if (snapping || !root) return;
    const r = Rover.get();
    if (!r || !r.takePhoto) return;
    snapping = true;
    ctrlKey = '';
    update(Rover.state);
    try {
      await r.takePhoto();
    } catch (e) {
      App.toast(t("Couldn't take photo"), { icon: 'error', kind: 'bad' });
    } finally {
      snapping = false;
      if (root) { ctrlKey = ''; update(Rover.state); }
    }
  }

  function onClick(e) {
    const b = e.target.closest('[data-act]');
    if (b) {
      const act = b.dataset.act, r = Rover.get(), m = Rover.state.mission;
      if (act === 'back') App.back();
      else if (act === 'stop') { App.android?.vibrate(60); r.emergencyStop(); }
      else if (act === 'pause') r.pause();
      else if (act === 'resume') r.resume();
      else if (act === 'comeback') r.comeBack();
      else if (act === 'field' && m) App.go('field', { sid: m.sid });
      else if (act === 'finish') { r.clearMission(); App.go('home'); }
      else if (act === 'start') App.go('home', { start: true });
      else if (act === 'photo') App.go('photo', { sid: b.dataset.sid, pid: b.dataset.pid });
      else if (act === 'snap') { snapPhoto(); return; }
      update(Rover.state);
      return;
    }
    // Fallback map pin tap when Leaflet is unavailable.
    const pin = e.target.closest('.fallback-map .pin');
    const m = Rover.state.mission;
    if (pin && m) App.go('photo', { sid: m.sid, pid: pin.dataset.pid });
  }

  // ---- photo toast ---------------------------------------------------------------------------------
  async function onPhoto({ session, photo }) {
    const m = Rover.state.mission;
    if (!root || (m && session.id !== m.sid)) return;
    lastMapAt = 0;
    if (gmap) {
      if (mapSid !== session.id) { mapSid = session.id; gmap.setSession(session); }
      else gmap.update();
    }
    await Photos.prepare(photo).catch(() => {});
    if (!root) return;
    const disease = photo.ai && typeof AI !== 'undefined' && AI.sick(photo.ai) ? AI.label(photo.ai) : '';
    const what = disease || (photo.cls === 'ok' ? t('looks healthy') : photo.cls === 'bad' ? t('looks unhealthy') : t('check this plant'));
    const extra = (photo.soil != null ? ' · ' + t('soil {soil}', { soil: photo.soil }) : '') + ' · ' + what;
    const tb = $('.toast', root);
    const thumb = Photos.thumb(photo) || photo.src || '';
    tb.dataset.act = 'photo'; tb.dataset.sid = session.id; tb.dataset.pid = photo.id;
    tb.innerHTML = (thumb ? `<img alt="" src="${esc(thumb)}">` : '') + `<span class="d h-${esc(photo.cls || 'none')}"></span>`
      + `<b>${t('Photo {n} · leaf {s}', { n: photo.n, s: photo.score ?? '—' })}</b><span class="m">${esc(extra)}</span>`;
    tb.hidden = false;
    root.classList.add('has-toast');
    tb.classList.remove('in'); void tb.offsetWidth; tb.classList.add('in');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      if (!root) return;
      $('.toast', root).hidden = true;
      root.classList.remove('has-toast');
    }, 5000);
    lastMapAt = 0;
    if (gmap) gmap.update();
  }

  // ---- live values ---------------------------------------------------------------------------------
  function update(st) {
    if (!root) return;
    const m = st.mission, s = m ? Sessions.get(m.sid) : null;
    root.classList.toggle('no-mission', !m);

    // Top bar
    show('.auto', !!m);
    if (m) {
      set('.auto .name', esc(s ? (lang() === 'tr' && I18N_TR[s.name] ? I18N_TR[s.name] : s.name) : ''));
      const end = m.state === 'done' && s && s.end ? s.end : Date.now();
      set('.auto .el', clock(end - (m.startedAt || (s && s.start) || Date.now())));
    }
    set('.bat', pct(st.battery == null ? null : Math.round(st.battery)));
    set('.bat-i', batteryIcon(st.battery));
    set('.gps', 'GPS ' + (st.gps ?? '—'));
    const [sigI, sigW] = signalWord(st.signal);
    set('.sig-i', sigI); set('.sig', sigW);

    // Live coordinates + full Field map shortcut
    const p = st.pos || FIELD.start;
    if (typeof GpsMap !== 'undefined' && GpsMap.formatLatLon && typeof FIELD_GEO !== 'undefined') {
      set('.coord-txt', esc(GpsMap.formatLatLon(FIELD_GEO.toLatLon(p.x, p.y))));
    }
    show('[data-act="field"]', !!(s && !s.noMap));

    missionCard(st, m, s);
    buttons(m, st);
    syncTopOffset();

    // Update live GPS map (at most ~2x a second, or right away on session change).
    const sid = s ? s.id : null;
    const now = performance.now();
    if (gmap) {
      if (sid !== mapSid) {
        mapSid = sid;
        gmap.setSession(s);
        requestAnimationFrame(() => { if (gmap) gmap.setFitPadding(calcPadding()); });
      }
      if (now - lastMapAt > 480) {
        lastMapAt = now;
        gmap.update();
      }
    } else {
      const pk = `${sid}:${m ? m.d.toFixed(1) : 0}:${p.x.toFixed(1)},${p.y.toFixed(1)}:${s ? s.photos.length : 0}`;
      if (pk !== lastPosKey && (now - lastMapAt > 480 || sid !== mapSid)) {
        lastPosKey = pk; mapSid = sid; lastMapAt = now;
        drawFallbackMap(s, st);
      }
    }
  }

  function missionCard(st, m, s) {
    const L = FIELD.length;
    if (!m) {
      set('.mission .k', t('GPS map'));
      set('.mission .t', t('No mission running'));
      show('.prog', false); show('.mission .row', false);
      set('.nx-i', 'my_location');
      set('.nx', !st.connected ? t('Rover offline · showing field map') : t('Rover ready · start a mission to scan the rows'));
      return;
    }
    show('.prog', true); show('.mission .row', true);
    const done = Math.round(clamp(m.d / L, 0, 1) * 100);
    $('.prog i', root).style.width = done + '%';
    set('.mission .done', t('{pct} done', { pct: done }));
    const rowTxt = t('Row {n} of {m}', { n: m.row || 1, m: FIELD.ROWS });
    let k, title = rowTxt, left, icon = 'photo_camera', next;
    if (m.state === 'running' && m.stopLeft > 0) {
      k = t('Mission · at a stop'); left = minutesText(secondsLeft(m));
      next = t('Now: photo + soil reading');
    } else if (m.state === 'running') {
      k = t('Mission · scanning'); left = minutesText(secondsLeft(m));
      const toStop = m.nextStop - m.d;
      next = m.nextStop > L ? t('Last part of the route') :
        t('Next stop in {n} m: photo + soil reading', { n: Math.max(1, Math.round(toStop)) });
    } else if (m.state === 'paused') {
      k = t('Mission · paused'); left = t('Paused'); icon = 'pause_circle';
      next = t('Tap Resume to carry on');
    } else if (m.state === 'stopped') {
      k = t('Mission · stopped'); left = t('Stopped'); icon = 'pan_tool';
      next = t('Rover stopped. Resume, or bring it back.');
    } else if (m.state === 'returning') {
      k = t('Mission · coming back');
      title = m.why === 'finished' ? t('All rows done') : m.why === 'battery' ? t('Battery low') : t('Coming back');
      let sec = (m.homeLeft || 0) / 0.4;
      if (st.kind === 'demo') sec /= (Settings.get('demoSpeed') || 1);
      left = minutesText(sec); icon = 'home_pin';
      next = t('Coming back · {n} m to go', { n: Math.max(0, m.homeLeft || 0).toFixed(m.homeLeft < 10 ? 1 : 0) });
    } else {   // done
      k = t('Mission · finished'); title = t('Back at the start'); icon = 'check_circle';
      left = s && s.end ? fmtMin(s.end - s.start) : '';
      const n = s ? s.photos.length : 0;
      next = t(n === 1 ? '1 photo · {d} m driven' : '{n} photos · {d} m driven', { n, d: Math.round(m.d) });
    }
    set('.mission .k', k);
    set('.mission .t', esc(title));
    set('.mission .left', left);
    set('.nx-i', icon);
    set('.nx', next);
  }

  // The buttons change with the mission state; only rebuild them when that state changes.
  function buttons(m, st) {
    const stateKey = m ? m.state : 'none';
    const realSnap = !m && st && st.kind === 'real' && st.connected;
    const key = stateKey + '|' + (realSnap ? '1' : '0') + '|' + (snapping ? '1' : '0');
    if (key === ctrlKey) return;
    ctrlKey = key;
    ['running', 'paused', 'stopped', 'returning', 'done'].forEach(x => root.classList.toggle('m-' + x, x === stateKey));
    const b = (act, icon, label, cls = 'surface', fill = false, dis = false) =>
      `<button class="cbtn ${cls}" data-act="${act}"${dis ? ' disabled' : ''}><span class="i${fill ? ' f' : ''}">${icon}</span>${label}</button>`;
    let html;
    if (stateKey === 'none') {
      html = realSnap
        ? b('snap', 'photo_camera', snapping ? t('Taking photo…') : t('Take photo'), 'primary', false, snapping)
          + b('start', 'play_arrow', t('Start mission'), 'surface', true)
        : b('start', 'play_arrow', t('Start mission'), 'primary', true);
    } else if (stateKey === 'running') html = b('pause', 'pause', t('Pause'), 'primary', true) + b('comeback', 'home_pin', t('Come back'), 'surface');
    else if (stateKey === 'paused' || stateKey === 'stopped') html = b('resume', 'play_arrow', t('Resume'), 'primary', true) + b('comeback', 'home_pin', t('Come back'), 'surface');
    else if (stateKey === 'returning') html = `<button class="cbtn surface" disabled><span class="i">home_pin</span>${t('Coming back…')}</button>`;
    else html = b('field', 'map', t('See on map'), 'primary') + b('finish', 'check', t('Done'), 'surface');
    $('.ctrl', root).innerHTML = html;
    requestAnimationFrame(() => { if (gmap && gmap.setFitPadding) gmap.setFitPadding(calcPadding()); });
  }

  function leave() {
    offs.forEach(f => f()); offs = [];
    clearTimeout(toastTimer); toastTimer = 0;
    if (gmap) { try { gmap.destroy(); } catch (_) {} gmap = null; }
    App.android?.keepAwake(false);
    root = null; mapSid = undefined; snapping = false;
  }

  App.screen('monitor', {
    nav: 'monitor',
    bars: { color: '#EDE9DD', dark: true },
    barsDark: { color: '#111913', dark: false },
    landscape: false,
    render, update, leave,
  });
})();
