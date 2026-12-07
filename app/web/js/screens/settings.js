// Settings screen. Every row reads its value from Settings and writes it back with Settings.set(),
// which saves it in the phone (localStorage). Theme and language changes make the shell re-draw
// every screen, so we remember the scroll position and put it back after the re-draw.
(() => {
  let keepScroll = null;   // scroll position to restore after a theme/language re-draw
  let rootEl = null;

  // The choices offered in the bottom sheets. Values are what Settings stores.
  const PHOTO_EVERY = [1, 2, 3, 5];
  const SOIL_EVERY = ['stop', 'other'];
  const RETURN_AT = [15, 20, 25, 30, 40];
  const DEMO_SPEED = [1, 4, 10];

  // Human text for each stored value (through t() so it follows the language)
  const photoText = n => t('Every {n} m', { n });
  const soilText = v => v === 'other' ? t('Every other stop') : t('At every stop');
  // Short date like "4 Dec" (the mockup's "Calibrated 4 Dec"), or "today"
  const shortDay = ms => new Date(ms).toDateString() === new Date().toDateString() ? t('today')
    : new Date(ms).toLocaleDateString(locale(), { day: 'numeric', month: 'short' });
  // The default name is a built-in English text, so translate it; a name the user typed stays as it is
  const roverName = () => Settings.get('roverName') === 'Tarlabot V2' ? t('Tarlabot V2') : Settings.get('roverName');
  const speedText = n => n === 1 ? t('Real speed 1×') : n === 4 ? t('Fast 4×') : t('Very fast 10×');

  // Small HTML builders so the template below stays readable
  const row = (act, icon, title, value, small) => `
    <button class="row tap" data-act="${act}">
      <span class="ic"><span class="i">${icon}</span></span>
      <span class="t">${title}${small ? `<small>${small}</small>` : ''}</span>
      <span class="v">${value}<span class="i">chevron_right</span></span>
    </button>`;
  const swRow = (key, icon, title, small) => `
    <button class="row tap" data-sw="${key}" role="switch" aria-checked="${!!Settings.get(key)}">
      <span class="ic"><span class="i">${icon}</span></span>
      <span class="t">${title}${small ? `<small>${small}</small>` : ''}</span>
      <span class="sw ${Settings.get(key) ? 'on' : ''}"></span>
    </button>`;
  const checkRow = (attr, val, on, lead, title, small) => `
    <button class="lang tap ${on ? 'on' : ''}" ${attr}="${val}">
      ${lead}
      <span class="t">${title}${small ? `<small>${small}</small>` : ''}</span>
      <span class="ck"><span class="i">check</span></span>
    </button>`;

  let activeModelCache = null;
  const trText = s => (s && lang() === 'tr' && I18N_TR[s] !== undefined) ? I18N_TR[s] : (s || '');
  const modelName = m => {
    if (!m) return t('Leaf disease AI');
    if (lang() === 'tr' && (m.tr_name || m.tr || m.name_tr)) return m.tr_name || m.tr || m.name_tr;
    return trText(m.name || m.title || m.id || '');
  };
  const modelDesc = m => {
    if (!m) return '';
    if (lang() === 'tr' && (m.tr_description || m.desc_tr || m.description_tr)) return m.tr_description || m.desc_tr || m.description_tr;
    return trText(m.description || m.desc || '');
  };
  const isCustomModel = m => !!(m && (m.custom || m.kind === 'custom' || m.source === 'custom' || String(m.id || '').startsWith('custom')));
  const isColabPack = m => {
    if (!m || isCustomModel(m)) return false;
    if (m.installed !== undefined) return !m.installed;
    if (m.kind) return m.kind === 'colab' || m.kind === 'pack';
    return !!m.trainable || m.colab === true;
  };
  const classCountOf = (m, st) => (m && (m.classCount || m.numClasses || (Array.isArray(m.classes) ? m.classes.length : m.classes)))
    || (st && st.meta && st.meta.classes && st.meta.classes.length) || null;
  function aiRowSummary() {
    const st = typeof AI !== 'undefined' && AI.status ? AI.status() : { ready: false, error: null, ms: 0, meta: null };
    const raw = typeof ModelLib !== 'undefined' && ModelLib.active ? ModelLib.active() : null;
    const act = (raw && typeof raw.then !== 'function' ? raw : null) || activeModelCache;
    const metaTitle = st.meta && (st.meta.name || st.meta.title || st.meta.model);
    const name = act ? modelName(act) : (metaTitle || t('Leaf disease AI'));
    const cls = classCountOf(act, st);
    const state = st.error ? t('Error') : st.ready ? t('Ready') : t('Loading…');
    const sub = (cls ? t('{n} classes', { n: cls }) + ' · ' : '') + state;
    return { name, sub };
  }

  function html() {
    const s = Settings.all();
    const demo = s.mode !== 'real';
    const aiInfo = aiRowSummary();
    const theme = (k, icon, label) =>
      `<button class="tap ${s.theme === k ? 'on' : ''}" data-theme-set="${k}"><span class="i">${icon}</span>${t(label)}</button>`;
    const flag = txt => `<span class="flag">${txt}</span>`;
    const modeIcon = icon => `<span class="flag"><span class="i">${icon}</span></span>`;

    return `
    <div class="hdr">
      <button class="iconbtn tap" data-act="back" aria-label="${t('Back')}"><span class="i">arrow_back</span></button>
      <h1>${t('Settings')}</h1>
    </div>
    <div class="body">
      <div class="sec">${t('Appearance')}</div>
      <div class="grp">
        <div class="row" style="padding-bottom:0"><div class="t">${t('Theme')}<small>${t("Follows your phone's setting")}</small></div></div>
        <div class="seg3">
          ${theme('system', 'brightness_auto', 'System')}
          ${theme('light', 'light_mode', 'Light')}
          ${theme('dark', 'dark_mode', 'Dark')}
        </div>
      </div>

      <div class="sec">${t('Language')}</div>
      <div class="grp">
        ${checkRow('data-lang-set', 'tr', lang() === 'tr', flag('TR'), 'Türkçe')}
        ${checkRow('data-lang-set', 'en', lang() === 'en', flag('EN'), 'English')}
      </div>

      <div class="sec">${t('Connection')}</div>
      <div class="grp">
        ${checkRow('data-mode-set', 'demo', demo, modeIcon('smart_toy'), t('Demo rover'), t('Pretend rover inside the app, for trying things out'))}
        ${checkRow('data-mode-set', 'real', !demo, modeIcon('wifi'), t('Real rover'), t('Your tarlAI on Wi-Fi'))}
        <button class="row tap ${demo ? 'dim' : ''}" data-act="address">
          <span class="ic"><span class="i">router</span></span>
          <span class="t">${t('Address')}<small class="conn"><span class="dot"></span><span class="ctext"></span></small></span>
          <span class="v">${esc(s.address)}<span class="i">chevron_right</span></span>
        </button>
      </div>

      <div class="sec">${t('Missions')}</div>
      <div class="grp">
        ${row('photoEvery', 'photo_camera', t('Photo every'), photoText(s.photoEvery))}
        ${row('soilEvery', 'water_drop', t('Soil reading'), soilText(s.soilEvery))}
        ${row('returnAt', 'battery_alert', t('Come back at battery'), pct(s.returnAt))}
      </div>

      <div class="sec">${t('AI & Models')}</div>
      <div class="grp">
        <button class="row tap" data-act="models">
          <span class="ic"><span class="i">biotech</span></span>
          <span class="t">${t('Model library')}<small class="ai-row-sub">${esc(aiInfo.sub)}</small></span>
          <span class="v ai-row-name">${esc(aiInfo.name)}<span class="i">chevron_right</span></span>
        </button>
      </div>

      <div class="sec">${t('Notifications')}</div>
      <div class="grp">
        ${swRow('notifyBad', 'eco', t('Unhealthy plant found'))}
        ${swRow('notifyDone', 'flag', t('Mission finished'))}
      </div>

      <div class="sec">${t('Rover')}</div>
      <div class="grp">
        ${row('name', 'badge', t('Name'), esc(roverName()))}
        ${row('soil', 'tune', t('Soil sensor'), t('Calibrated {d}', { d: shortDay(s.soilCalibrated) }))}
        <div class="row">
          <span class="ic"><span class="i">videocam</span></span>
          <span class="t">${t('Camera limits')}</span>
          <span class="v">${t('Pan ±60° · Tilt ±30°')}</span>
        </div>
      </div>

      ${demo ? `
      <div class="sec">${t('Demo')}</div>
      <div class="grp">
        ${row('demoSpeed', 'speed', t('Demo speed'), speedText(s.demoSpeed))}
        ${swRow('demoOffline', 'wifi_off', t('Simulate lost connection'), t('The app acts as if the rover is out of reach'))}
        <button class="row tap" data-act="charge">
          <span class="ic"><span class="i">battery_charging_full</span></span>
          <span class="t">${t('Charge battery')}<small>${t('Sets the demo battery to {pct}', { pct: 100 })}</small></span>
        </button>
        <button class="row tap danger" data-act="reset">
          <span class="ic"><span class="i">restart_alt</span></span>
          <span class="t">${t('Reset demo data')}<small>${t('Brings back the example missions')}</small></span>
        </button>
      </div>` : ''}

      <div class="sec">${t('About')}</div>
      <div class="grp">
        <div class="row">
          <span class="ic"><span class="i">info</span></span>
          <span class="t">${t('App version')}</span>
          <span class="v">0.1.0</span>
        </div>
      </div>
      <p class="note">${t('Leaf health is a colour estimate, not a disease diagnosis.')}</p>
    </div>`;
  }

  // A bottom sheet with a title and a list of choices; the current one has a check mark.
  function choose(title, choices, current, label, onPick, intro) {
    const el = App.sheet(`
      <div class="set-sheet">
        <h2>${title}</h2>
        ${intro ? `<p>${intro}</p>` : ''}
        <div class="grp">
          ${choices.map(c => `
            <button class="lang tap ${c === current ? 'on' : ''}" data-v="${c}">
              <span class="t">${label(c)}</span>
              <span class="ck"><span class="i">check</span></span>
            </button>`).join('')}
        </div>
      </div>`);
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-v]');
      if (!b) return;
      // data-v is always a string; give numbers back as numbers
      const v = choices.find(c => String(c) === b.dataset.v);
      App.closeSheet();
      onPick(v);
    });
  }

  // Set a value, then redraw this screen (keeping the scroll) so the row shows the new value.
  function save(key, value) {
    keepScroll = rootEl && $('.body', rootEl) ? $('.body', rootEl).scrollTop : null;
    Settings.set(key, value);
    if (key === 'theme' || key === 'lang') applyTheme();   // the shell re-renders on these keys itself
    else App.rerender();
  }

  // Soil sensor: explain the two calibration steps. The real rover does it with its own
  // calibration script; in the demo the button just pretends and stores today's date.
  function soilSheet() {
    const el = App.sheet(`
      <div class="set-sheet">
        <h2>${t('Soil sensor')}</h2>
        <p>${t('Calibrated {d}', { d: fmtDayLong(Settings.get('soilCalibrated')) })}</p>
        <p>${t('The sensor is set up in two steps so it knows what "dry" and "wet" look like:')}</p>
        <ol class="steps">
          <li><span class="n">1</span><span><b>${t('Probe in air')}</b><small>${t('Hold the probe in the air and wait for the reading. This is {pct} (dry).', { pct: 0 })}</small></span></li>
          <li><span class="n">2</span><span><b>${t('Probe in water')}</b><small>${t('Put the probe in a glass of water. This is {pct} (wet).', { pct: 100 })}</small></span></li>
        </ol>
        <button class="btn primary tap" data-act="recal"><span class="i">tune</span>${t('Recalibrate')}</button>
      </div>`);
    $('[data-act=recal]', el).addEventListener('click', () => {
      App.closeSheet();
      save('soilCalibrated', Date.now());
      App.toast(t('Soil sensor calibrated'), { icon: 'check_circle', kind: 'ok' });
    });
  }

  async function refreshActiveCache() {
    if (typeof ModelLib !== 'undefined' && ModelLib.active) {
      try { activeModelCache = await ModelLib.active(); } catch (_) {}
      screen.update(Rover.state);
    }
  }

  async function applyModelChange(toastText) {
    if (typeof Segment !== 'undefined' && Segment.clearCache) Segment.clearCache();
    Photos.clearCache?.();
    if (typeof AI !== 'undefined' && AI.reload) await AI.reload();
    await refreshActiveCache();
    if (toastText) App.toast(toastText, { icon: 'biotech', kind: 'ok' });
  }

  function modelsSheet() {
    if (typeof AI !== 'undefined' && AI.load && !AI.ready && !AI.error) AI.load();
    let onnxFile = null, jsonFile = null, busy = false, errMsg = '';
    const el = App.sheet(`<div class="set-sheet ai-msheet"><p>${t('Loading…')}</p></div>`);

    async function draw() {
      if (!el.isConnected) return;
      const st = typeof AI !== 'undefined' && AI.status ? AI.status() : { ready: false, error: null, ms: 0, meta: null };
      let list = typeof ModelLib !== 'undefined' && ModelLib.list ? await ModelLib.list() : [];
      let act = typeof ModelLib !== 'undefined' && ModelLib.active ? await ModelLib.active() : null;
      if (act) activeModelCache = act;
      if (!el.isConnected) return;
      if (!Array.isArray(list)) list = [];
      const activeId = (act && act.id) || (st.meta && st.meta.model) || '';
      const installed = list.filter(m => !isColabPack(m));
      const packs = list.filter(m => isColabPack(m));
      const dotCls = st.error ? 'err' : st.ready ? 'ok' : 'wait';
      const stTxt = st.error ? t('Error') : st.ready ? t('Ready') : t('Loading…');
      const actName = act ? modelName(act) : (st.meta && (st.meta.name || st.meta.title || st.meta.model)) ? (st.meta.name || st.meta.title || st.meta.model) : t('Leaf disease AI');
      const actCls = classCountOf(act, st);

      const installedHtml = installed.length ? installed.map(m => {
        const on = m.id === activeId;
        const custom = isCustomModel(m);
        const nCls = classCountOf(m, on ? st : null);
        const desc = modelDesc(m);
        const sub = [nCls ? t('{n} classes', { n: nCls }) : '', desc].filter(Boolean).join(' · ');
        return `
          <div class="ai-mrow${on ? ' on' : ''}">
            <button class="lang tap${on ? ' on' : ''}" data-msel="${esc(m.id)}" ${busy ? 'disabled' : ''}>
              <span class="ic"><span class="i">${custom ? 'tune' : 'biotech'}</span></span>
              <span class="t">
                <span class="ai-mtitle">${esc(modelName(m))}${custom ? ` <em class="ai-mbadge">${esc(t('Custom'))}</em>` : ''}</span>
                ${sub ? `<small>${esc(sub)}</small>` : ''}
              </span>
              <span class="ck"><span class="i">check</span></span>
            </button>
            ${custom ? `<button class="ai-mdel tap" data-mdel="${esc(m.id)}" aria-label="${esc(t('Delete'))}" ${busy ? 'disabled' : ''}><span class="i">delete</span></button>` : ''}
          </div>`;
      }).join('') : `
        <div class="ai-mrow on">
          <div class="lang on">
            <span class="ic"><span class="i">biotech</span></span>
            <span class="t"><span class="ai-mtitle">${esc(actName)}</span>${actCls ? `<small>${esc(t('{n} classes', { n: actCls }))}</small>` : ''}</span>
            <span class="ck"><span class="i">check</span></span>
          </div>
        </div>`;

      const packsHtml = packs.length ? `
        <div class="ai-mlab">${esc(t('Colab-trainable packs'))}</div>
        <div class="grp ai-packs">${packs.map(p => {
          const nCls = classCountOf(p, null);
          const desc = modelDesc(p);
          const url = p.colabUrl || p.url || '';
          return `
            <div class="ai-pack">
              <div class="ai-pack-top">
                <b>${esc(modelName(p))}</b>
                <span class="ai-cbadge">${esc(t('Train in Colab'))}</span>
              </div>
              ${desc || nCls ? `<small>${esc([nCls ? t('{n} classes', { n: nCls }) : '', desc].filter(Boolean).join(' · '))}</small>` : ''}
              ${url && navigator.onLine ? `<a class="ai-clink" href="${esc(url)}" target="_blank" rel="noopener noreferrer"><span class="i">open_in_new</span>${esc(t('Open in Colab'))}</a>` : ''}
            </div>`;
        }).join('')}</div>` : '';

      el.innerHTML = `
        <div class="set-sheet ai-msheet">
          <h2>${esc(t('Model library'))}</h2>
          <div class="ai-mstat">
            <i class="dot ${dotCls}"></i>
            <span><b>${esc(actName)}</b>${actCls ? ` · ${esc(t('{n} classes', { n: actCls }))}` : ''} · ${esc(stTxt)}${st.ready && st.ms ? ` (${st.ms} ms)` : ''}</span>
          </div>
          ${st.error ? `<p class="ai-merr">${esc(st.error)}</p>` : ''}

          <div class="ai-mlab">${esc(t('Installed models'))}</div>
          <div class="grp">${installedHtml}</div>

          <div class="ai-mlab">${esc(t('Import custom model'))}</div>
          <div class="ai-imp">
            <input type="file" accept=".onnx" class="ai-f-onnx" hidden>
            <input type="file" accept=".json" class="ai-f-json" hidden>
            <div class="ai-fpicks">
              <button type="button" class="ai-fbtn tap" data-pick="onnx" ${busy ? 'disabled' : ''}>
                <span class="i">neurology</span>
                <span><b>.onnx</b><small>${esc(onnxFile ? onnxFile.name : t('Choose ONNX model file'))}</small></span>
              </button>
              <button type="button" class="ai-fbtn tap" data-pick="json" ${busy ? 'disabled' : ''}>
                <span class="i">data_object</span>
                <span><b>.json</b><small>${esc(jsonFile ? jsonFile.name : t('Choose metadata JSON file'))}</small></span>
              </button>
            </div>
            ${errMsg ? `<p class="ai-merr">${esc(errMsg)}</p>` : ''}
            <button type="button" class="btn primary tap" data-act="import" ${busy ? 'disabled' : ''}>
              <span class="i">upload_file</span>${esc(busy ? t('Loading…') : t('Import model (.onnx + .json)'))}
            </button>
          </div>

          ${packsHtml}
          <p class="ai-colab-note"><span class="ai-cbadge">${esc(t('Train in Colab'))}</span><span>${esc(t('Train new crops with {file}, then import the exported files above.', { file: 'ai/tarlai_train_colab.ipynb' }))}</span></p>
        </div>`;
    }

    el.addEventListener('change', e => {
      if (e.target.classList.contains('ai-f-onnx') && e.target.files[0]) {
        onnxFile = e.target.files[0]; errMsg = ''; draw();
      } else if (e.target.classList.contains('ai-f-json') && e.target.files[0]) {
        jsonFile = e.target.files[0]; errMsg = ''; draw();
      }
    });

    el.addEventListener('click', async e => {
      if (busy) return;
      const pick = e.target.closest('[data-pick]');
      if (pick) {
        const inp = $(pick.dataset.pick === 'onnx' ? '.ai-f-onnx' : '.ai-f-json', el);
        if (inp) inp.click();
        return;
      }
      const del = e.target.closest('[data-mdel]');
      if (del && typeof ModelLib !== 'undefined' && ModelLib.remove) {
        const id = del.dataset.mdel;
        const curAct = ModelLib.active ? await ModelLib.active() : null;
        const wasActive = curAct && curAct.id === id;
        busy = true; errMsg = ''; draw();
        try {
          await ModelLib.remove(id);
          if (wasActive) await applyModelChange(t('Model removed'));
          else { await refreshActiveCache(); App.toast(t('Model removed'), { icon: 'delete', kind: 'ok' }); }
        } catch (err) {
          errMsg = String(err && err.message || err);
        }
        busy = false; draw();
        return;
      }
      const sel = e.target.closest('[data-msel]');
      if (sel && typeof ModelLib !== 'undefined' && ModelLib.select) {
        const id = sel.dataset.msel;
        const curAct = ModelLib.active ? await ModelLib.active() : null;
        if (curAct && curAct.id === id) return;
        busy = true; errMsg = ''; draw();
        try {
          const picked = await ModelLib.select(id);
          const nextAct = picked || (ModelLib.active ? await ModelLib.active() : null);
          await applyModelChange(t('Model switched to {name}', { name: nextAct ? modelName(nextAct) : id }));
        } catch (err) {
          errMsg = String(err && err.message || err);
          App.toast(errMsg || t('Could not switch model'), { icon: 'error', kind: 'bad' });
        }
        busy = false; draw();
        return;
      }
      const imp = e.target.closest('[data-act=import]');
      if (imp) {
        if (!onnxFile) { const inp = $('.ai-f-onnx', el); if (inp) inp.click(); return; }
        if (!jsonFile) { const inp = $('.ai-f-json', el); if (inp) inp.click(); return; }
        if (typeof ModelLib === 'undefined' || !ModelLib.importCustom) {
          errMsg = t('Model library is not available.'); draw(); return;
        }
        busy = true; errMsg = ''; draw();
        try {
          const imported = await ModelLib.importCustom(onnxFile, jsonFile);
          if (imported && imported.id && ModelLib.select) {
            const curAct = ModelLib.active ? await ModelLib.active() : null;
            if (!curAct || curAct.id !== imported.id) await ModelLib.select(imported.id);
          }
          const name = imported ? modelName(imported) : onnxFile.name;
          onnxFile = null; jsonFile = null;
          await applyModelChange(t('Model imported: {name}', { name }));
        } catch (err) {
          errMsg = String(err && err.message || err);
          App.toast(errMsg || t('Could not import model'), { icon: 'error', kind: 'bad' });
        }
        busy = false; draw();
      }
    });

    draw();
  }

  async function onClick(e) {
    const b = e.target.closest('button');
    if (!b || !rootEl.contains(b)) return;
    const d = b.dataset;
    if (d.themeSet) return save('theme', d.themeSet);
    if (d.langSet) return save('lang', d.langSet);
    if (d.modeSet) { if (d.modeSet !== Settings.get('mode')) save('mode', d.modeSet); return; }
    if (d.sw) return save(d.sw, !Settings.get(d.sw));
    switch (d.act) {
      case 'back': return App.back();
      case 'address': {
        const v = await App.prompt(t('Rover address'), Settings.get('address'), t('Save'));
        const a = (v || '').replace(/\s+/g, '');   // an address never has spaces
        if (a && a !== Settings.get('address')) save('address', a);
        return;
      }
      case 'photoEvery':
        return choose(t('Photo every'), PHOTO_EVERY, Settings.get('photoEvery'), photoText, v => save('photoEvery', v),
          t('The rover stops this often to take a photo.'));
      case 'soilEvery':
        return choose(t('Soil reading'), SOIL_EVERY, Settings.get('soilEvery'), soilText, v => save('soilEvery', v),
          t('Reading the soil less often makes the mission faster.'));
      case 'returnAt':
        return choose(t('Come back at battery'), RETURN_AT, Settings.get('returnAt'), pct, v => save('returnAt', v),
          t('When the battery gets this low, the rover drives back to the start by itself.'));
      case 'models': return modelsSheet();
      case 'demoSpeed':
        return choose(t('Demo speed'), DEMO_SPEED, Settings.get('demoSpeed'), speedText, v => save('demoSpeed', v));
      case 'name': {
        const v = await App.prompt(t('Rover name'), roverName(), t('Save'));
        if (v && v.trim()) save('roverName', v.replace(/\s+/g, ' ').trim().slice(0, 30));
        return;
      }
      case 'soil': return soilSheet();
      case 'charge':
        Rover.get().charge();
        return App.toast(t('Demo battery charged'), { icon: 'battery_charging_full', kind: 'ok' });
      case 'reset': {
        const ok = await App.confirm(t('Reset demo data?'),
          t('All missions and photos in the demo are deleted and the example missions come back.'), t('Reset'), true);
        if (!ok) return;
        Sessions.reset();
        localStorage.removeItem('tarlai.demo');
        return App.toast(t('Demo data reset'), { icon: 'restart_alt', kind: 'ok' });
      }
    }
  }

  const screen = {
    nav: 'home',
    bars: { color: '#F4F1E8', dark: true },
    barsDark: { color: '#0E1511', dark: false },
    render(root) {
      rootEl = root;
      root.innerHTML = html();
      root.addEventListener('click', onClick);
      if (keepScroll != null) { $('.body', root).scrollTop = keepScroll; keepScroll = null; }
      if (typeof AI !== 'undefined' && AI.load && !AI.ready && !AI.error) AI.load();
      refreshActiveCache();
      screen.update(Rover.state);
    },
    // Live connection dot + AI model status (cheap: only touches text when changed)
    update(st) {
      if (!rootEl) return;
      const dot = $('.conn .dot', rootEl), txt = $('.conn .ctext', rootEl);
      if (dot && txt) {
        // In demo mode the address is not used, so say that instead of a misleading "Connected"
        const demo = Settings.get('mode') !== 'real';
        const on = !!(st && st.connected);
        dot.className = 'dot ' + (demo ? 'none' : on ? 'on' : 'off');
        const label = demo ? t('Only used by the real rover') : on ? t('Connected') : t('Not connected');
        if (txt.textContent !== label) txt.textContent = label;
      }
      const aiName = $('.ai-row-name', rootEl), aiSub = $('.ai-row-sub', rootEl);
      if (aiName && aiSub) {
        const info = aiRowSummary();
        if (aiName.firstChild && aiName.firstChild.nodeType === 3 && aiName.firstChild.nodeValue !== info.name) {
          aiName.firstChild.nodeValue = info.name;
        }
        if (aiSub.textContent !== info.sub) aiSub.textContent = info.sub;
      }
    },
    leave() { rootEl = null; },
  };
  App.screen('settings', screen);
})();
