// The phone app "shell": switches screens, draws the bottom bar, shows toasts and bottom sheets,
// and talks to the Android wrapper (status bar colour, landscape, vibration).
// Each screen lives in js/screens/<name>.js and registers itself with App.screen(name, {...}).
const App = (() => {
  const screens = {};
  const android = window.Android && window.Android.isApp ? window.Android : null;
  let stack = [];            // history: [{name, params}]
  let cur = null;            // {name, params, def, root}
  let root, layer;

  const NAV = [
    ['home', 'home', 'Home'], ['monitor', 'videocam', 'Monitor'],
    ['field', 'map', 'Field'], ['photos', 'photo_library', 'Photos'],
  ];

  function screen(name, def) { screens[name] = def; }

  function navBar(active) {
    return `<nav class="nav">${NAV.map(([n, ic, label]) =>
      `<a class="${n === active ? 'on' : ''}" data-nav="${n}" role="button"><span class="pill"><span class="i">${ic}</span></span>${t(label)}</a>`).join('')}</nav>`;
  }

  function paint() {
    const def = cur.def;
    if (cur.root) { try { cur.prevDef?.leave?.(); } catch (e) { console.error(e); } }
    const el = document.createElement('div');
    el.className = 'screen scr-' + cur.name;
    root.replaceChildren(el);
    cur.root = el;
    try { def.render(el, cur.params || {}); } catch (e) { console.error(e); el.innerHTML = `<div class="crash">${esc(e.message)}</div>`; }
    if (def.nav !== null && def.nav !== undefined) root.insertAdjacentHTML('beforeend', navBar(def.nav));
    // Android: status bar colour + orientation
    const dark = document.documentElement.dataset.theme === 'dark';
    const bars = (dark && def.barsDark) || def.bars || { color: dark ? '#0E1511' : '#F4F1E8', dark: !dark };
    if (android) {
      android.bars(bars.color, !!bars.dark);
      android.landscape(!!def.landscape);
    }
    document.querySelector('meta[name=theme-color]').content = bars.color;
    document.body.classList.toggle('land', !!def.landscape);
    if (def.update) try { def.update(Rover.state); } catch (e) { console.error(e); }
  }

  function show(name, params, mode) {
    const def = screens[name];
    if (!def) { console.warn('no screen', name); return; }
    const prevDef = cur && cur.def;
    if (prevDef?.leave) try { prevDef.leave(); } catch (e) { console.error(e); }
    closeSheet(true);
    if (mode === 'push' && cur) stack.push({ name: cur.name, params: cur.params });
    cur = { name, params: params || {}, def };
    paint();
  }

  function go(name, params) { if (cur && cur.name === name && JSON.stringify(cur.params) === JSON.stringify(params || {})) return; show(name, params, 'push'); }
  function replace(name, params) { show(name, params, 'replace'); }
  function back() {
    if (sheetEl) { closeSheet(); return true; }
    if (cur?.def.back && cur.def.back()) return true;
    const prev = stack.pop();
    if (prev) { show(prev.name, prev.params, 'replace'); return true; }
    if (cur && cur.name !== 'home') { show('home', {}, 'replace'); return true; }
    return false;
  }
  function rerender() { if (cur) { if (cur.def.leave) try { cur.def.leave(); } catch (e) {} paint(); } }

  // ---------------------------------------------------------------- toasts
  function toast(text, o = {}) {
    const el = document.createElement('div');
    el.className = 'toast-msg ' + (o.kind || '');
    el.innerHTML = (o.img ? `<img src="${o.img}" alt="">` : `<span class="i">${o.icon || ({ ok: 'check_circle', warn: 'warning', bad: 'eco' }[o.kind] || 'info')}</span>`) + `<span class="tx">${esc(text)}</span>`;
    if (o.onTap) { el.classList.add('tap'); el.onclick = () => { el.remove(); o.onTap(); }; }
    document.getElementById('toasts').appendChild(el);
    requestAnimationFrame(() => el.classList.add('in'));
    setTimeout(() => { el.classList.remove('in'); setTimeout(() => el.remove(), 300); }, o.ms || 3200);
  }

  // ---------------------------------------------------------------- bottom sheets
  let sheetEl = null, sheetOpts = null;
  function sheet(html, o = {}) {
    closeSheet(true);
    sheetOpts = o;
    layer.innerHTML = `<div class="sheet-dim"></div><div class="app-sheet"><div class="grab"></div><div class="sheet-body">${html}</div></div>`;
    layer.classList.add('open');
    sheetEl = layer.querySelector('.app-sheet');
    layer.querySelector('.sheet-dim').onclick = () => closeSheet();
    requestAnimationFrame(() => layer.classList.add('in'));
    return sheetEl.querySelector('.sheet-body');
  }
  function closeSheet(now) {
    if (!sheetEl) return;
    const o = sheetOpts; sheetEl = null; sheetOpts = null;
    layer.classList.remove('in');
    const done = () => { if (!sheetEl) { layer.classList.remove('open'); layer.innerHTML = ''; } };
    if (now) done(); else setTimeout(done, 240);
    o?.onClose?.();
  }
  function confirm(title, text, okLabel, danger) {
    return new Promise(res => {
      let answered = false;
      const b = sheet(`<h2 class="sh-title">${esc(title)}</h2>${text ? `<p class="sh-text">${esc(text)}</p>` : ''}
        <div class="sh-acts"><button class="btn ghost" data-a="no">${t('Cancel')}</button><button class="btn ${danger ? 'danger' : 'primary'}" data-a="yes">${esc(okLabel || t('OK'))}</button></div>`,
        { onClose: () => { if (!answered) res(false); } });
      b.querySelectorAll('[data-a]').forEach(x => x.onclick = () => { answered = true; res(x.dataset.a === 'yes'); closeSheet(); });
    });
  }
  function prompt(title, value, okLabel) {
    return new Promise(res => {
      let answered = false;
      const b = sheet(`<h2 class="sh-title">${esc(title)}</h2>
        <textarea class="sh-input" rows="${(value || '').length > 40 ? 4 : 2}">${esc(value || '')}</textarea>
        <div class="sh-acts"><button class="btn ghost" data-a="no">${t('Cancel')}</button><button class="btn primary" data-a="yes">${esc(okLabel || t('Save'))}</button></div>`,
        { onClose: () => { if (!answered) res(null); } });
      const inp = b.querySelector('textarea');
      setTimeout(() => { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }, 250);
      b.querySelectorAll('[data-a]').forEach(x => x.onclick = () => { answered = true; res(x.dataset.a === 'yes' ? inp.value.trim() : null); closeSheet(); });
    });
  }

  // ---------------------------------------------------------------- start
  function boot() {
    applyTheme();
    document.body.innerHTML = '<div id="app"></div><div id="layer" class="layer"></div><div id="toasts"></div>';
    root = document.getElementById('app');
    layer = document.getElementById('layer');
    root.addEventListener('click', e => {
      const n = e.target.closest('[data-nav]');
      if (!n) return;
      const name = n.dataset.nav;
      stack = [];
      if (!cur || cur.name !== name) { show(name, {}, 'replace'); return; }
      if (cur.root) {
        const scrollers = new Set([cur.root, ...cur.root.querySelectorAll('.home-wrap, .scroll, .body, .f-body, .f-map')]);
        let scrolled = false;
        for (const sc of scrollers) {
          if (sc.scrollTop > 0) {
            sc.scrollTo ? sc.scrollTo({ top: 0, behavior: 'smooth' }) : (sc.scrollTop = 0);
            scrolled = true;
          }
        }
        if (!scrolled) {
          for (const sc of cur.root.querySelectorAll('*')) {
            if (sc.scrollTop > 0) {
              sc.scrollTo ? sc.scrollTo({ top: 0, behavior: 'smooth' }) : (sc.scrollTop = 0);
            }
          }
        }
      }
    });
    Rover.start();

    // Theme / language changes redraw the current screen right away.
    Settings.on(k => { if (k === 'theme' || k === 'lang') { applyTheme(); rerender(); } });
    matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { applyTheme(); rerender(); });

    // Lost the rover? Show the offline screen; go back when it answers again.
    let offlineFrom = null;
    const checkConn = () => {
      const on = Rover.state.connected;
      if (!on && cur && cur.name !== 'offline' && cur.name !== 'settings') {
        offlineFrom = { name: cur.name, params: cur.params };
        show('offline', {}, 'replace');
      } else if (on && cur && cur.name === 'offline') {
        const to = offlineFrom || { name: 'home', params: {} };
        offlineFrom = null;
        show(to.name, to.params, 'replace');
      }
    };
    Rover.on('connection', checkConn);
    Rover.on('changed', () => setTimeout(checkConn, 2500));

    // Live values, about 5 times a second.
    setInterval(() => { if (cur?.def.update) try { cur.def.update(Rover.state); } catch (e) { console.error(e); } }, 200);

    window.tarlaiBack = back;               // Android back button
    window.addEventListener('keydown', e => { if (e.key === 'Escape') back(); });

    show('home', {}, 'replace');
    // Real rover: give it a moment to connect before showing "can't reach".
    setTimeout(checkConn, Rover.state.kind === 'real' ? 3000 : 0);
  }

  return {
    screen, go, back, replace, rerender, toast, sheet, closeSheet, confirm, prompt, boot, android, navBar,
    get current() { return cur ? { name: cur.name, params: cur.params } : null; },
  };
})();

Object.assign(I18N_TR, { "Cancel": "Vazgeç", "OK": "Tamam", "Save": "Kaydet" });
