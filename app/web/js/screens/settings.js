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

  function html() {
    const s = Settings.all();
    const demo = s.mode !== 'real';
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
      screen.update(Rover.state);
    },
    // Live connection dot next to the address (cheap: only touches two elements)
    update(st) {
      if (!rootEl) return;
      const dot = $('.conn .dot', rootEl), txt = $('.conn .ctext', rootEl);
      if (!dot) return;
      // In demo mode the address is not used, so say that instead of a misleading "Connected"
      const demo = Settings.get('mode') !== 'real';
      const on = !!(st && st.connected);
      dot.className = 'dot ' + (demo ? 'none' : on ? 'on' : 'off');
      const label = demo ? t('Only used by the real rover') : on ? t('Connected') : t('Not connected');
      if (txt.textContent !== label) txt.textContent = label;
    },
    leave() { rootEl = null; },
  };
  App.screen('settings', screen);
})();
