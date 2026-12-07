// MONITOR: the live mission view (like a drone app). Landscape first, with a portrait layout too.
// The camera picture fills the screen; status chips, a mini map, the mission card and the buttons float on top.
// Everything is filled in from Rover.state in update() (~5x per second) - render() only builds the skeleton.
(() => {
  let root = null, offs = [], toastTimer = 0, lastMapAt = 0, mapSid = null, ctrlKey = '', drag = null, lookAt = 0;

  // ---- small helpers -------------------------------------------------------------------------------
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
  // Same rule as the brief: drive time at 0.3 m/s + 6 s per stop still to come, faster in a sped-up demo.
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

  // ---- the skeleton ---------------------------------------------------------------------------------
  function render(el) {
    root = el;
    const camUrl = Rover.get().cameraUrl();
    el.innerHTML = `
      <div class="feed">
        ${camUrl ? `<img class="cam-img" alt="" src="${esc(camUrl)}">` : `<div class="cam-demo"></div>`}
      </div>
      <div class="shade"></div>
      <div class="drag" aria-label="${t('Drag to look around')}"></div>
      <div class="nocam" hidden><span class="i">videocam_off</span>${t('Camera not available')}</div>

      <div class="topbar">
        <button class="round glass" data-act="back" aria-label="${t('Back')}"><span class="i">arrow_back</span></button>
        <div class="auto glass" hidden><span class="tag"><i></i>${t('AUTO')}</span><b class="name"></b><span class="el num"></span></div>
        <div class="mini glass"><span class="i bat-i">battery_horiz_075</span><span class="num bat"></span></div>
        <div class="mini glass"><span class="i">satellite_alt</span><span class="gps num"></span></div>
        <div class="mini glass"><span class="i sig-i">wifi</span><span class="sig"></span></div>
      </div>
      <button class="stop" data-act="stop"><span class="i f">pan_tool</span>${t('STOP')}</button>
      <div class="live glass"><i></i><span class="lv num"></span></div>
      <div class="hint glass" hidden><span class="i">pan_tool_alt</span>${t('Drag to look around')}</div>

      <button class="toast" hidden></button>

      <div class="dock">
        <div class="map" hidden>
          <div class="svgbox"></div>
          <div class="lbl"><span class="i">near_me</span>${t('Live map')}</div>
          <button class="exp" data-act="field" aria-label="${t('Open map')}"><span class="i">open_in_full</span></button>
        </div>
        <div class="mission glass">
          <div class="k"></div>
          <div class="t"></div>
          <div class="prog"><i></i></div>
          <div class="row"><span class="num done"></span><span class="num left"></span></div>
          <div class="next"><span class="i nx-i">photo_camera</span><span class="nx"></span></div>
        </div>
        <div class="ctrl"></div>
      </div>`;
    ctrlKey = ''; mapSid = null; lastMapAt = 0;

    // One click handler for every button on the screen (buttons are rebuilt as the mission changes).
    el.addEventListener('click', onClick);
    const img = $('.cam-img', el);
    if (img) img.addEventListener('error', () => { img.dataset.bad = '1'; });
    // Look around by dragging the picture (only when the rover is not busy driving a mission).
    const pad = $('.drag', el);
    pad.addEventListener('pointerdown', dragStart);
    pad.addEventListener('pointermove', dragMove);
    pad.addEventListener('pointerup', dragEnd);
    pad.addEventListener('pointercancel', dragEnd);

    offs.push(Rover.on('photo', onPhoto));
    App.android?.keepAwake(true);     // the screen must stay on while you watch the rover
    update(Rover.state);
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
      update(Rover.state);
      return;
    }
    // A photo pin on the mini map opens that photo.
    const pin = e.target.closest('.map .pin');
    const m = Rover.state.mission;
    if (pin && m) App.go('photo', { sid: m.sid, pid: pin.dataset.pid });
  }

  // ---- drag to look around -----------------------------------------------------------------------------
  function canLook() { const m = Rover.state.mission; return !m || ['paused', 'stopped', 'done'].includes(m.state); }
  function dragStart(e) {
    if (!canLook()) return;
    drag = { x: e.clientX, y: e.clientY, pan: Rover.state.pan, tilt: Rover.state.tilt, id: e.pointerId };
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function dragMove(e) {
    if (!drag || e.pointerId !== drag.id) return;
    // The whole screen width = about 120 degrees, so one swipe across turns the head end to end.
    const k = 120 / root.clientWidth;
    const pan = clamp(drag.pan - (e.clientX - drag.x) * k, -60, 60);
    const tilt = clamp(drag.tilt + (e.clientY - drag.y) * k, -30, 30);
    // Not more than ~12 commands per second, so the rover's Wi-Fi link is not flooded.
    const now = performance.now();
    if (now - lookAt > 80) { lookAt = now; Rover.get().look(Math.round(pan), Math.round(tilt)); }
  }
  function dragEnd(e) {
    if (!drag) return;
    dragMove(e); lookAt = 0; dragMove(e);    // send the final position too
    drag = null;
  }

  // ---- photo toast ---------------------------------------------------------------------------------
  async function onPhoto({ session, photo }) {
    const m = Rover.state.mission;
    if (!root || !m || session.id !== m.sid) return;
    await Photos.prepare(photo).catch(() => {});
    if (!root) return;
    const what = photo.cls === 'ok' ? t('looks healthy') : photo.cls === 'bad' ? t('looks unhealthy') : t('check this plant');
    const extra = (photo.soil != null ? ' · ' + t('soil {soil}', { soil: photo.soil }) : '') + ' · ' + what;
    const tb = $('.toast', root);
    tb.dataset.act = 'photo'; tb.dataset.sid = session.id; tb.dataset.pid = photo.id;
    tb.innerHTML = `<img alt="" src="${Photos.thumb(photo)}"><span class="d h-${esc(photo.cls || 'none')}"></span>`
      + `<b>${t('Photo {n} · leaf {s}', { n: photo.n, s: photo.score ?? '—' })}</b><span class="m">${esc(extra)}</span>`;
    tb.hidden = false;
    tb.classList.remove('in'); void tb.offsetWidth; tb.classList.add('in');   // restart the slide-in animation
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { if (root) $('.toast', root).hidden = true; }, 5000);
    lastMapAt = 0;    // draw the new pin right away
  }

  // ---- live values ---------------------------------------------------------------------------------
  function update(st) {
    if (!root) return;
    const m = st.mission, s = m ? Sessions.get(m.sid) : null;
    root.classList.toggle('no-mission', !m);

    // Camera picture
    const img = $('.cam-img', root), demo = $('.cam-demo', root);
    show('.nocam', !st.camera || (img && img.dataset.bad === '1'));
    if (demo) {
      demo.hidden = !st.camera;
      // Turning the head slides the picture; while driving it also sways a little, so it feels live.
      const d = m ? m.d : 0, moving = m && m.state === 'running' && !m.stopLeft;
      const sway = moving ? Math.sin(d * 2.2) * 1.4 : 0, bob = moving ? Math.sin(d * 5.3) * 0.6 : 0;
      const x = -st.pan / 60 * 12 + sway, y = st.tilt / 30 * 12 + bob + 2;
      const zoom = 1 + (d % 3) * 0.012;      // slowly grows toward the next plant, then starts again
      demo.style.transform = `translate(${x.toFixed(2)}%, ${y.toFixed(2)}%) scale(${zoom.toFixed(3)})`;
    }

    // Top bar
    show('.auto', !!m);
    if (m) {
      set('.auto .name', esc(s ? t(s.name) : ''));
      const end = m.state === 'done' && s && s.end ? s.end : Date.now();
      set('.auto .el', clock(end - (m.startedAt || (s && s.start) || Date.now())));
    }
    set('.bat', pct(st.battery == null ? null : Math.round(st.battery)));
    set('.bat-i', batteryIcon(st.battery));
    set('.gps', 'GPS ' + (st.gps ?? '—'));
    const [sigI, sigW] = signalWord(st.signal);
    set('.sig-i', sigI); set('.sig', sigW);
    set('.lv', t('LIVE · Pan {p}° Tilt {t}°', { p: fmtDeg(st.pan), t: fmtDeg(st.tilt) }));
    show('.hint', !m);     // the hint is only needed when nothing else is going on
    root.classList.toggle('can-look', canLook());

    // Mini map (redrawing the whole SVG about twice a second is cheap enough)
    const mapOn = !!(m && s && !s.noMap && typeof FieldMap !== 'undefined');
    show('.map', mapOn);
    const now = performance.now();
    if (mapOn && (now - lastMapAt > 480 || mapSid !== s.id)) {
      lastMapAt = now; mapSid = s.id;
      $('.map .svgbox', root).innerHTML = FieldMap.svg(s, { orient: 'landscape', live: true, mode: 'leaf',
        slice: !matchMedia('(orientation: portrait)').matches });   // fill the box in landscape; in portrait the box is too wide, show it all
    }

    missionCard(st, m, s);
    buttons(m);
  }
  const fmtDeg = v => { const n = Math.round(v || 0); return n < 0 ? '−' + -n : String(n); };   // real minus sign, like the mockup

  function missionCard(st, m, s) {
    const L = FIELD.length;
    if (!m) {
      set('.mission .k', t('Camera'));
      set('.mission .t', t('No mission running'));
      show('.prog', false); show('.mission .row', false);
      set('.nx-i', 'pan_tool_alt'); set('.nx', t('Drag the picture to look around'));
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
  function buttons(m) {
    const key = m ? m.state : 'none';
    if (key === ctrlKey) return;
    ctrlKey = key;
    ['running', 'paused', 'stopped', 'returning', 'done'].forEach(x => root.classList.toggle('m-' + x, x === key));
    const b = (act, icon, label, cls = 'glass', fill = false) =>
      `<button class="cbtn ${cls}" data-act="${act}"><span class="i${fill ? ' f' : ''}">${icon}</span>${label}</button>`;
    let html;
    if (key === 'none') html = b('start', 'play_arrow', t('Start mission'), 'light', true);
    else if (key === 'running') html = b('pause', 'pause', t('Pause'), 'light', true) + b('comeback', 'home_pin', t('Come back'));
    else if (key === 'paused' || key === 'stopped') html = b('resume', 'play_arrow', t('Resume'), 'light', true) + b('comeback', 'home_pin', t('Come back'));
    else if (key === 'returning') html = `<button class="cbtn glass" disabled><span class="i">home_pin</span>${t('Coming back…')}</button>`;
    else html = b('field', 'map', t('See on map'), 'light') + b('finish', 'check', t('Done'));
    $('.ctrl', root).innerHTML = html;
  }

  function leave() {
    offs.forEach(f => f()); offs = [];
    clearTimeout(toastTimer);
    App.android?.keepAwake(false);
    root = null; drag = null;
  }

  App.screen('monitor', {
    nav: null,
    bars: { color: '#000000', dark: false },
    barsDark: { color: '#000000', dark: false },
    landscape: true,
    render, update, leave,
  });
})();
