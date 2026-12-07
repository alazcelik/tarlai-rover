// tarlAI Studio – "Settings" view: theme, language, which rover to talk to, demo tools, about.
// Settings.set() saves to localStorage at once; rover.js rebuilds the rover itself when
// 'mode' or 'address' changes, so this view only has to show the new state.
(() => {
  let timer = null, unsub = null;

  // Two-way choice used by the theme buttons (looks like the phone's settings).
  const seg = (key, opts) => `<div class="sr-seg3">${opts.map(([v, icon, label]) =>
    `<button data-set="${key}" data-v="${v}" class="${Settings.get(key) === v ? 'on' : ''}"><span class="i">${icon}</span>${esc(t(label))}</button>`).join('')}</div>`;

  function statusHtml() {
    const st = Rover.state || {};
    const real = Settings.get('mode') === 'real';
    const on = !!st.connected;
    const text = on ? (real ? t('Connected to the real rover') : t('Demo rover is running'))
      : (real ? t('Not connected – is the rover on and on the same Wi-Fi?') : t('Demo rover is offline (switched off in demo tools)'));
    return `<i class="dot" style="background:${on ? 'var(--leaf)' : 'var(--stop)'}"></i>${esc(text)}`;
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
            <div class="sr-status">${statusHtml()}</div>
          </div>

          <div class="sr-shd">${esc(t('Demo tools'))}</div>
          <div class="panel sr-grp">
            <div class="sr-row"><div class="sr-ic"><span class="i">restart_alt</span></div>
              <div class="sr-t">${esc(t('Reset demo data'))}<small>${esc(t('Deletes all sessions and notes, then puts back the four sample sessions.'))}</small></div>
              <button class="tbtn sr-danger" data-act="reset"><span class="i">delete_sweep</span>${esc(t('Reset'))}</button></div>
          </div>
        </div>
      </div>`;
  }

  async function ask(title, text) {
    // Use the shell's own dialog if it has one, else the browser's.
    if (Studio.confirm) return Studio.confirm(title, text, t('Reset'), true);
    return window.confirm(title + '\n\n' + text);
  }

  Studio.view('settings', {
    render(main) {
      main.innerHTML = '<div class="sr-root sr-settings"></div>';
      const root = main.firstElementChild;
      root.innerHTML = html();

      root.addEventListener('click', async e => {
        const b = e.target.closest('[data-set],[data-act]');
        if (!b || b.disabled) return;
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

      // Keep the connection line live without rebuilding the page (the address box keeps focus).
      const upd = () => { const el = $('.sr-status', root); if (el) el.innerHTML = statusHtml(); };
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
