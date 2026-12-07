// tarlAI Studio: the computer app. This file is the "shell": the dark side bar, switching between
// views, toasts and file downloads. Each view lives in its own js/studio-*.js file and registers with
//   Studio.view('photos', { render(main, params) {}, leave() {} });
// Views: sessions, photos, trends, reports, settings.

// A session name made by the app itself ("Tomato rows") is translated; a name the user typed is shown as is.
function sessionName(s) {
  const n = s && s.name || '';
  return lang() === 'tr' && I18N_TR[n] !== undefined ? I18N_TR[n] : n;
}

const Studio = (() => {
  const views = {};
  let curName = null, curParams = {}, curView = null;
  const main = () => $('#main');

  // ---------------------------------------------------------------- views
  function view(name, def) {
    views[name] = def;
    // If this view was asked for before its file finished loading, show it now.
    if (curName === name && !curView) show();
  }

  function go(name, params = {}) {
    if (curView && curView.leave) { try { curView.leave(); } catch (e) { console.error(e); } }
    curName = name; curParams = params; curView = null;
    saveHash();
    show();
  }

  function show() {
    const m = main();
    m.innerHTML = '';
    m.className = 'main v-' + curName;
    m.scrollTop = 0;
    const v = views[curName];
    if (!v) {
      // The file for this view is missing (or still loading): say so instead of a blank page.
      m.innerHTML = `<div class="st-empty"><span class="i">hourglass_empty</span><b>${esc(t('Coming soon'))}</b></div>`;
    } else {
      curView = v;
      try { v.render(m, curParams); } catch (e) { console.error(e); }
    }
    renderSide();
  }

  // Draw the current view again (after a language/theme change), keeping its params.
  function rerender() { if (curName) go(curName, curParams); }

  // Remember the view in the address bar, so reloading the page comes back to the same place.
  function saveHash() {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(curParams || {})) if (v != null && typeof v !== 'object') q.set(k, v);
    const h = '#' + curName + (q.toString() ? '?' + q : '');
    if (location.hash !== h) history.replaceState(null, '', h);
  }
  function readHash() {
    const m = location.hash.match(/^#(\w+)(?:\?(.*))?$/);
    if (!m) return null;
    return { name: m[1], params: Object.fromEntries(new URLSearchParams(m[2] || '')) };
  }

  // ---------------------------------------------------------------- toast + download
  function toast(text, opts = {}) {
    const box = $('#toasts');
    const el = document.createElement('div');
    el.className = 'toast' + (opts.kind ? ' ' + opts.kind : '');
    el.innerHTML = `<span class="i f">${opts.icon || (opts.kind === 'bad' ? 'error' : opts.kind === 'warn' ? 'warning' : 'check_circle')}</span><span>${esc(text)}</span>`;
    box.appendChild(el);
    requestAnimationFrame(() => el.classList.add('on'));
    setTimeout(() => { el.classList.remove('on'); setTimeout(() => el.remove(), 300); }, opts.ms || 3200);
  }

  // Save text as a file on the computer (the browser shows its normal download).
  function download(filename, text, mime = 'text/plain') {
    const type = /charset/.test(mime) ? mime : mime + ';charset=utf-8';
    const blob = text instanceof Blob ? text : new Blob([text], { type });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }

  // ---------------------------------------------------------------- side bar
  const NAV = [
    { name: 'sessions', icon: 'map', label: 'Sessions', count: () => Sessions.all().length },
    { name: 'photos', icon: 'photo_library', label: 'All photos', count: () => Sessions.allPhotos().length },
    { name: 'trends', icon: 'monitoring', label: 'Trends' },
    { name: 'reports', icon: 'description', label: 'Reports' },
    { name: 'settings', icon: 'settings', label: 'Settings' },
  ];

  function renderSide() {
    const side = $('#side');
    const all = Sessions.all();
    // Which session is "open" right now: the one the sessions view shows (or the newest).
    const openSid = curName === 'sessions' ? (curParams.sid || (Sessions.latest() || {}).id) : null;
    side.innerHTML = `
      <div class="logo"><img src="assets/tarlai-mark.svg" alt="">tarlAI Studio</div>
      <nav class="navs">${NAV.map(n => `
        <button class="navi${curName === n.name ? ' on' : ''}" data-go="${n.name}">
          <span class="i">${n.icon}</span>${esc(t(n.label))}${n.count ? `<span class="cnt num">${n.count()}</span>` : ''}
        </button>`).join('')}</nav>
      <div class="sect">${esc(t('Recent sessions'))}</div>
      <div class="sess">${all.length ? all.map(s => `
        <button data-sid="${esc(s.id)}" class="${s.id === openSid ? 'on' : ''}">
          <span class="nm">${s.status === 'running' ? '<i class="dot live"></i>' : ''}${esc(sessionName(s))}</span>
          <small>${esc(fmtDay(s.start))} · ${esc(t('{n} photos', { n: s.photos.length }))}</small>
        </button>`).join('') : `<div class="none">${esc(t('No sessions yet'))}</div>`}</div>
      <div class="rov">
        <img src="assets/rover_hero.png" alt="">
        <div><b id="rovName"></b><span id="rovStatus"></span></div>
      </div>`;
    updateRover(true);
  }

  // Rover card text. Called often (status events), so only touch the page when something changed.
  let lastRov = '';
  function updateRover(force) {
    const st = Rover.get() && Rover.state;
    let dot = 'var(--mute)', text = t('Offline');
    if (st && st.connected) {
      dot = 'var(--sprout)';
      if (st.kind === 'demo') text = t('Demo rover');
      else text = t('Online') + ' · ' + String(Settings.get('address') || '').replace(/^https?:\/\//, '').replace(/:\d+$/, '');
    }
    const name = Settings.get('roverName') || 'Field rover';
    const key = name + '|' + text + '|' + dot + '|' + lang();
    if (!force && key === lastRov) return;
    lastRov = key;
    const nm = $('#rovName'), stEl = $('#rovStatus');
    if (!nm) return;
    nm.textContent = name === 'Field rover' ? t(name) : name;
    stEl.innerHTML = `<i class="dot" style="background:${dot}"></i>${esc(text)}`;
  }

  // ---------------------------------------------------------------- start
  function boot() {
    applyTheme();
    Rover.start();
    // Clicks in the side bar (one listener for all buttons).
    $('#side').addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.go) go(b.dataset.go, b.dataset.go === 'sessions' && curName === 'sessions' ? curParams : {});
      else if (b.dataset.sid) go('sessions', { sid: b.dataset.sid });
    });
    Rover.on('status', () => updateRover());
    Rover.on('connection', () => updateRover());
    Rover.on('changed', () => updateRover(true));
    // Session list changed (new photo, note, new session): refresh the counts and the recent list.
    Sessions.on(() => renderSide());
    // Language or theme changed in Settings: draw everything again.
    Settings.on(k => {
      if (k === 'lang' || k === 'theme') { applyTheme(); rerender(); }
      else if (k === 'roverName') updateRover(true);
    });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (Settings.get('theme') === 'system') applyTheme(); });
    const h = readHash();
    go(h && h.name ? h.name : 'sessions', h ? h.params : {});
  }
  // The view files load after this one; start once all scripts have run.
  document.addEventListener('DOMContentLoaded', boot);

  // Simple yes/no question (the browser's own box; good enough on a computer).
  function confirm(title, text) { return Promise.resolve(window.confirm(title + (text ? '\n\n' + text : ''))); }

  return {
    view, go, rerender, toast, download, confirm,
    remember: saveHash,      // a view changed its params (e.g. selected photo): update the address bar
    get current() { return curName; },
    get params() { return curParams; },
  };
})();
