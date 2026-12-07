// tarlAI Studio – "Settings" view: theme, language, which rover to talk to, demo tools, about.
// Settings.set() saves to localStorage at once; rover.js rebuilds the rover itself when
// 'mode' or 'address' changes, so this view only has to show the new state.
(() => {
  let timer = null, unsub = null;
  let modelState = { list: [], act: null };
  let onnxFile = null, jsonFile = null, aiBusy = false, aiErr = '';

  // Two-way choice used by the theme buttons (looks like the phone's settings).
  const seg = (key, opts) => `<div class="sr-seg3">${opts.map(([v, icon, label]) =>
    `<button data-set="${key}" data-v="${v}" class="${Settings.get(key) === v ? 'on' : ''}"><span class="i">${icon}</span>${esc(t(label))}</button>`).join('')}</div>`;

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

  function statusHtml() {
    const st = Rover.state || {};
    const real = Settings.get('mode') === 'real';
    const on = !!st.connected;
    const text = on ? (real ? t('Connected to the real rover') : t('Demo rover is running'))
      : (real ? t('Not connected – is the rover on and on the same Wi-Fi?') : t('Demo rover is offline (switched off in demo tools)'));
    return `<i class="dot" style="background:${on ? 'var(--leaf)' : 'var(--stop)'}"></i>${esc(text)}`;
  }

  function aiStatusHtml() {
    const st = typeof AI !== 'undefined' && AI.status ? AI.status() : { ready: false, error: null, ms: 0, meta: null };
    const act = modelState.act;
    const metaTitle = st.meta && (st.meta.name || st.meta.title || st.meta.model);
    const name = act ? modelName(act) : (metaTitle || t('Leaf disease AI'));
    const cls = classCountOf(act, st);
    const dotCol = st.error ? 'var(--stop)' : st.ready ? 'var(--leaf)' : 'var(--amber)';
    const state = st.error ? t('Error') : st.ready ? t('Ready') : t('Loading…');
    const bits = [name];
    if (cls) bits.push(t('{n} classes', { n: cls }));
    bits.push(state + (st.ready && st.ms ? ` · ${st.ms} ms` : ''));
    return `<i class="dot" style="background:${dotCol}"></i><span><b>${esc(bits[0])}</b>${bits.length > 1 ? ' · ' + esc(bits.slice(1).join(' · ')) : ''}</span>`;
  }

  function aiPanelHtml() {
    const st = typeof AI !== 'undefined' && AI.status ? AI.status() : { ready: false, error: null, ms: 0, meta: null };
    const list = modelState.list || [];
    const act = modelState.act;
    const activeId = (act && act.id) || (st.meta && st.meta.model) || '';
    const installed = list.filter(m => !isColabPack(m));
    const packs = list.filter(m => isColabPack(m));
    const metaTitle = st.meta && (st.meta.name || st.meta.title || st.meta.model);
    const actName = act ? modelName(act) : (metaTitle || t('Leaf disease AI'));
    const actCls = classCountOf(act, st);

    const installedHtml = installed.length ? installed.map(m => {
      const on = m.id === activeId;
      const custom = isCustomModel(m);
      const nCls = classCountOf(m, on ? st : null);
      const desc = modelDesc(m);
      const sub = [nCls ? t('{n} classes', { n: nCls }) : '', desc].filter(Boolean).join(' · ');
      return `
        <div class="sr-ai-row${on ? ' on' : ''}">
          <button class="sr-lang${on ? ' on' : ''}" data-msel="${esc(m.id)}" ${aiBusy ? 'disabled' : ''}>
            <span class="sr-ic"><span class="i">${custom ? 'tune' : 'biotech'}</span></span>
            <span class="sr-t">${esc(modelName(m))}${custom ? ` <em class="sr-ai-badge">${esc(t('Custom'))}</em>` : ''}${sub ? `<small>${esc(sub)}</small>` : ''}</span>
            <span class="sr-ck"><span class="i">check</span></span>
          </button>
          ${custom ? `<button class="sr-ai-del" data-mdel="${esc(m.id)}" title="${esc(t('Delete'))}" aria-label="${esc(t('Delete'))}" ${aiBusy ? 'disabled' : ''}><span class="i">delete</span></button>` : ''}
        </div>`;
    }).join('') : `
      <div class="sr-ai-row on">
        <div class="sr-lang on">
          <span class="sr-ic"><span class="i">biotech</span></span>
          <span class="sr-t">${esc(actName)}${actCls ? `<small>${esc(t('{n} classes', { n: actCls }))}</small>` : ''}</span>
          <span class="sr-ck"><span class="i">check</span></span>
        </div>
      </div>`;

    const packsHtml = packs.length ? `
      <div class="sr-ai-sub">${esc(t('Colab-trainable packs'))}</div>
      <div class="sr-ai-packs">
        ${packs.map(p => {
          const nCls = classCountOf(p, null);
          const desc = modelDesc(p);
          const url = p.colabUrl || p.url || '';
          return `
            <div class="sr-ai-pack">
              <div class="sr-ai-pack-top">
                <b>${esc(modelName(p))}</b>
                <span class="sr-ai-cbadge">${esc(t('Train in Colab'))}</span>
              </div>
              ${desc || nCls ? `<small>${esc([nCls ? t('{n} classes', { n: nCls }) : '', desc].filter(Boolean).join(' · '))}</small>` : ''}
              ${url && navigator.onLine ? `<a class="sr-ai-clink" href="${esc(url)}" target="_blank" rel="noopener noreferrer"><span class="i">open_in_new</span>${esc(t('Open in Colab'))}</a>` : ''}
            </div>`;
        }).join('')}
      </div>` : '';

    return `
      <div class="sr-status sr-ai-status">${aiStatusHtml()}</div>
      ${st.error ? `<div class="sr-ai-err">${esc(st.error)}</div>` : ''}
      <div class="sr-ai-sub">${esc(t('Installed models'))}</div>
      <div class="sr-ai-list">${installedHtml}</div>
      <div class="sr-ai-sub">${esc(t('Import custom model'))}</div>
      <div class="sr-ai-imp">
        <div class="sr-ai-fpicks">
          <label class="sr-ai-fbtn">
            <input type="file" accept=".onnx" class="sr-f-onnx" ${aiBusy ? 'disabled' : ''}>
            <span class="i">neurology</span>
            <span><b>.onnx</b><small>${esc(onnxFile ? onnxFile.name : t('Choose ONNX model file'))}</small></span>
          </label>
          <label class="sr-ai-fbtn">
            <input type="file" accept=".json" class="sr-f-json" ${aiBusy ? 'disabled' : ''}>
            <span class="i">data_object</span>
            <span><b>.json</b><small>${esc(jsonFile ? jsonFile.name : t('Choose metadata JSON file'))}</small></span>
          </label>
        </div>
        ${aiErr ? `<div class="sr-ai-err">${esc(aiErr)}</div>` : ''}
        <button class="tbtn p sr-ai-impbtn" data-act="import-model" ${aiBusy ? 'disabled' : ''}>
          <span class="i">upload_file</span>${esc(aiBusy ? t('Loading…') : t('Import model (.onnx + .json)'))}
        </button>
      </div>
      ${packsHtml}
      <div class="sr-ai-colab"><span class="sr-ai-cbadge">${esc(t('Train in Colab'))}</span><span>${esc(t('Train new crops with {file}, then import the exported files above.', { file: 'ai/tarlai_train_colab.ipynb' }))}</span></div>`;
  }

  function html() {
    const mode = Settings.get('mode');
    return `
      <div class="top">
        <div><h1>${esc(t('Settings'))}</h1><div class="meta">${esc(t('Saved on this computer'))}</div></div>
      </div>
      <div class="sr-sbody">
        <div class="sr-scol">
          <div class="sr-shd">${esc(t('Appearance'))}</div>
          <div class="panel sr-grp">
            <div class="sr-row"><div class="sr-t">${esc(t('Theme'))}<small>${esc(t('System follows your computer\'s setting'))}</small></div></div>
            ${seg('theme', [['system', 'brightness_auto', 'System'], ['light', 'light_mode', 'Light'], ['dark', 'dark_mode', 'Dark']])}
          </div>

          <div class="sr-shd">${esc(t('Language'))}</div>
          <div class="panel sr-grp">
            ${[['tr', 'TR', 'Türkçe'], ['en', 'EN', 'English']].map(([v, f, n]) => `
              <button class="sr-lang${lang() === v ? ' on' : ''}" data-set="lang" data-v="${v}"><span class="sr-flag">${f}</span><span class="sr-t">${n}</span><span class="sr-ck"><span class="i">check</span></span></button>`).join('')}
          </div>

          <div class="sr-shd">${esc(t('About'))}</div>
          <div class="panel sr-grp">
            <div class="sr-row sr-about"><img src="assets/tarlai-mark.svg" alt=""><div class="sr-t">tarlAI Studio<small>${esc(t('Look through the rover\'s photos, compare sessions and make reports.'))}</small></div></div>
            <div class="sr-row"><div class="sr-ic"><span class="i">info</span></div><div class="sr-t">${esc(t('App version'))}</div><div class="sr-v">0.1.0</div></div>
            <div class="sr-row"><div class="sr-ic"><span class="i">eco</span></div><div class="sr-t">${esc(t('Leaf health is a colour estimate, not a disease diagnosis.'))}</div></div>
            <div class="sr-row"><div class="sr-ic"><span class="i">lock</span></div><div class="sr-t">${esc(t('Your photos stay on this computer and the rover. Nothing is sent to the internet.'))}</div></div>
          </div>
        </div>

        <div class="sr-scol">
          <div class="sr-shd">${esc(t('Rover connection'))}</div>
          <div class="panel sr-grp">
            <div class="sr-modes">
              <button class="sr-mode${mode === 'demo' ? ' on' : ''}" data-set="mode" data-v="demo"><span class="i">smart_toy</span><b>${esc(t('Demo rover'))}</b><small>${esc(t('A pretend rover with sample photos. Good for trying the app.'))}</small></button>
              <button class="sr-mode${mode === 'real' ? ' on' : ''}" data-set="mode" data-v="real"><span class="i">agriculture</span><b>${esc(t('Real rover'))}</b><small>${esc(t('Talks to the tarlAI rover over Wi-Fi.'))}</small></button>
            </div>
            <div class="sr-addr${mode === 'real' ? '' : ' off'}">
              <label for="sr-addr">${esc(t('Rover address'))}</label>
              <div class="sr-addrrow">
                <input id="sr-addr" type="text" spellcheck="false" autocomplete="off" value="${esc(Settings.get('address'))}" placeholder="192.168.4.1:8000" ${mode === 'real' ? '' : 'disabled'}>
                <button class="tbtn p" data-act="save" ${mode === 'real' ? '' : 'disabled'}><span class="i">save</span>${esc(t('Save'))}</button>
              </div>
              <small>${esc(t('Shown on the rover\'s screen or in your router. Port 8000 is added if you leave it out.'))}</small>
            </div>
            <div class="sr-status sr-rov-status">${statusHtml()}</div>
          </div>

          <div class="sr-shd">${esc(t('AI & Model Library'))}</div>
          <div class="panel sr-grp sr-ai-panel">${aiPanelHtml()}</div>

          <div class="sr-shd">${esc(t('Demo tools'))}</div>
          <div class="panel sr-grp">
            <div class="sr-row"><div class="sr-ic"><span class="i">restart_alt</span></div>
              <div class="sr-t">${esc(t('Reset demo data'))}<small>${esc(t('Deletes all sessions and notes, then puts back the four sample sessions.'))}</small></div>
              <button class="tbtn sr-danger" data-act="reset"><span class="i">delete_sweep</span>${esc(t('Reset'))}</button></div>
          </div>
        </div>
      </div>`;
  }

  async function refreshModels(root) {
    let list = typeof ModelLib !== 'undefined' && ModelLib.list ? await ModelLib.list() : [];
    let act = typeof ModelLib !== 'undefined' && ModelLib.active ? await ModelLib.active() : null;
    if (!Array.isArray(list)) list = [];
    modelState = { list, act };
    const panel = root && $('.sr-ai-panel', root);
    if (panel) panel.innerHTML = aiPanelHtml();
  }

  async function applyModelChange(root, msg) {
    if (typeof Segment !== 'undefined' && Segment.clearCache) Segment.clearCache();
    Photos.clearCache?.();
    if (typeof AI !== 'undefined' && AI.reload) await AI.reload();
    await refreshModels(root);
    if (msg) Studio.toast(msg);
  }

  async function ask(title, text, okLabel) {
    // Use the shell's own dialog if it has one, else the browser's.
    if (Studio.confirm) return Studio.confirm(title, text, okLabel || t('Reset'), true);
    return window.confirm(title + '\n\n' + text);
  }

  Studio.view('settings', {
    render(main) {
      main.innerHTML = '<div class="sr-root sr-settings"></div>';
      const root = main.firstElementChild;
      if (typeof AI !== 'undefined' && AI.load && !AI.ready && !AI.error) AI.load();
      if (typeof ModelLib !== 'undefined') {
        const rawL = ModelLib.list ? ModelLib.list() : [];
        const rawA = ModelLib.active ? ModelLib.active() : null;
        if (Array.isArray(rawL) && (!rawA || typeof rawA.then !== 'function')) {
          modelState = { list: rawL, act: rawA };
        }
      }
      root.innerHTML = html();
      refreshModels(root);

      root.addEventListener('change', e => {
        if (e.target.classList.contains('sr-f-onnx') && e.target.files[0]) {
          onnxFile = e.target.files[0]; aiErr = '';
          const p = $('.sr-ai-panel', root); if (p) p.innerHTML = aiPanelHtml();
        } else if (e.target.classList.contains('sr-f-json') && e.target.files[0]) {
          jsonFile = e.target.files[0]; aiErr = '';
          const p = $('.sr-ai-panel', root); if (p) p.innerHTML = aiPanelHtml();
        }
      });

      root.addEventListener('click', async e => {
        const b = e.target.closest('[data-set],[data-act],[data-msel],[data-mdel]');
        if (!b || b.disabled) return;
        if (b.dataset.msel && typeof ModelLib !== 'undefined' && ModelLib.select) {
          if (aiBusy) return;
          const id = b.dataset.msel;
          if (modelState.act && modelState.act.id === id) return;
          aiBusy = true; aiErr = '';
          $('.sr-ai-panel', root).innerHTML = aiPanelHtml();
          try {
            const picked = await ModelLib.select(id);
            const nextAct = picked || (ModelLib.active ? await ModelLib.active() : null);
            await applyModelChange(root, t('Model switched to {name}', { name: nextAct ? modelName(nextAct) : id }));
          } catch (err) {
            aiErr = String(err && err.message || err);
            Studio.toast(aiErr || t('Could not switch model'), { kind: 'bad' });
          }
          aiBusy = false;
          if (root.isConnected) await refreshModels(root);
          return;
        }
        if (b.dataset.mdel && typeof ModelLib !== 'undefined' && ModelLib.remove) {
          if (aiBusy) return;
          const id = b.dataset.mdel;
          if (!await ask(t('Delete model?'), t('This removes the custom model from this computer.'), t('Delete'))) return;
          const wasActive = modelState.act && modelState.act.id === id;
          aiBusy = true; aiErr = '';
          $('.sr-ai-panel', root).innerHTML = aiPanelHtml();
          try {
            await ModelLib.remove(id);
            if (wasActive) await applyModelChange(root, t('Model removed'));
            else { Studio.toast(t('Model removed')); }
          } catch (err) {
            aiErr = String(err && err.message || err);
          }
          aiBusy = false;
          if (root.isConnected) await refreshModels(root);
          return;
        }
        if (b.dataset.act === 'import-model') {
          if (aiBusy) return;
          if (!onnxFile) { const inp = $('.sr-f-onnx', root); if (inp) inp.click(); return; }
          if (!jsonFile) { const inp = $('.sr-f-json', root); if (inp) inp.click(); return; }
          if (typeof ModelLib === 'undefined' || !ModelLib.importCustom) {
            aiErr = t('Model library is not available.');
            $('.sr-ai-panel', root).innerHTML = aiPanelHtml();
            return;
          }
          aiBusy = true; aiErr = '';
          $('.sr-ai-panel', root).innerHTML = aiPanelHtml();
          try {
            const imported = await ModelLib.importCustom(onnxFile, jsonFile);
            if (imported && imported.id && ModelLib.select) {
              const cur = ModelLib.active ? await ModelLib.active() : null;
              if (!cur || cur.id !== imported.id) await ModelLib.select(imported.id);
            }
            const name = imported ? modelName(imported) : onnxFile.name;
            onnxFile = null; jsonFile = null;
            await applyModelChange(root, t('Model imported: {name}', { name }));
          } catch (err) {
            aiErr = String(err && err.message || err);
            Studio.toast(aiErr || t('Could not import model'), { kind: 'bad' });
          }
          aiBusy = false;
          if (root.isConnected) await refreshModels(root);
          return;
        }
        if (b.dataset.set) {
          const k = b.dataset.set, v = b.dataset.v;
          if (Settings.get(k) === v) return;
          Settings.set(k, v);
          if (k === 'theme' || k === 'lang') { applyTheme(); Studio.rerender(); }
          else root.innerHTML = html();          // mode: just redraw this page
          return;
        }
        if (b.dataset.act === 'save') {
          const v = $('#sr-addr', root).value.trim();
          if (!v) { Studio.toast(t('Type the rover\'s address first')); return; }
          Settings.set('address', v);
          Studio.toast(t('Saved. Connecting to {a}…', { a: v }));
          root.innerHTML = html();
        } else if (b.dataset.act === 'reset') {
          if (!await ask(t('Reset demo data?'), t('Deletes all sessions and notes, then puts back the four sample sessions.'))) return;
          Sessions.reset();
          localStorage.removeItem('tarlai.demo');
          Studio.toast(t('Demo data reset'));
          Studio.rerender();
        }
      });
      // Enter in the address box = Save
      root.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'sr-addr') $('[data-act=save]', root).click(); });

      // Keep connection + AI status lines live without rebuilding the page (preserves input focus & file pickers).
      const upd = () => {
        const el = $('.sr-rov-status', root); if (el) el.innerHTML = statusHtml();
        const ael = $('.sr-ai-status', root); if (ael) ael.innerHTML = aiStatusHtml();
      };
      clearInterval(timer); timer = setInterval(upd, 1000);
      if (unsub) unsub();
      unsub = Rover.on('connection', upd);
    },
    leave() {
      clearInterval(timer); timer = null;
      if (unsub) { unsub(); unsub = null; }
    },
  });
})();
