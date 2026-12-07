// "Can't reach the rover" screen.
// The shell opens this screen by itself when Rover.state.connected goes false,
// and leaves it by itself when the connection comes back. So this screen only
// has to explain what to check and keep trying to reconnect.

(() => {
  const RETRY_EVERY = 5;   // seconds between automatic tries
  const TRYING_FOR = 1500; // ms the "Trying…" label stays, so a tap feels like it did something

  let timer = null;        // 1-second countdown interval
  let tryingUntil = 0;     // while Date.now() < this, the button shows "Trying…"
  let left = RETRY_EVERY;  // seconds until the next automatic try

  // One reconnect attempt. In real mode the rover object opens a new WebSocket.
  // In demo mode there is nothing to reconnect: the demo rover checks the
  // demoOffline setting on its own, so we only show "Trying…".
  function tryNow(root) {
    tryingUntil = Date.now() + TRYING_FOR;
    left = RETRY_EVERY;
    try { Rover.get()?.reconnect?.(); } catch (e) { console.warn('reconnect failed', e); }
    paint(root);
    // Put the normal label back once the "Trying…" time is over.
    setTimeout(() => paint(root), TRYING_FOR + 20);
  }

  // Refresh only the bits that change (button label + countdown line).
  function paint(root) {
    const btn = root.querySelector('.retry-btn');
    const line = root.querySelector('.retry');
    if (!btn || !line) return;
    const trying = Date.now() < tryingUntil;
    btn.classList.toggle('busy', trying);
    btn.disabled = trying;
    btn.innerHTML = trying
      ? `<span class="i spin">progress_activity</span>${esc(t('Trying…'))}`
      : `<span class="i">refresh</span>${esc(t('Try again'))}`;
    line.textContent = trying ? t('Trying to connect…') : t('Trying again automatically in {n} s', { n: left });
  }

  // Step 2 differs: the demo shows the rover's own hotspot name like the
  // mockup, the real rover shows the address the app is actually looking for.
  function step2() {
    if (Settings.get('mode') === 'real') {
      return `<b>${esc(t("Join the rover's Wi-Fi"))}</b><span>${esc(t('The app looks for it at {addr}', { addr: Settings.get('address') }))}</span>`;
    }
    return `<b>${esc(t('Join "tarlAI-rover" Wi-Fi'))}</b><span>${esc(t("In your phone's Wi-Fi settings"))}</span>`;
  }

  App.screen('offline', {
    nav: null,
    bars: { color: '#F4F1E8', dark: true },
    barsDark: { color: '#0E1511', dark: false },

    render(root) {
      const demoLink = Settings.get('mode') !== 'real' && Settings.get('demoOffline');
      const wifi = !!App.android; // the Wi-Fi settings shortcut only exists inside the Android app
      root.innerHTML = `
        <div class="scroll">
          <div class="art" aria-hidden="true">
            <img src="assets/rover_hero.png" alt="">
            <div class="bub"><span class="i">wifi_off</span></div>
          </div>
          <div class="wrap">
            <h1>${esc(t("Can't reach the rover"))}</h1>
            <p class="sub">${esc(t('Your phone and the rover need to be on the same Wi-Fi. Check these, then try again.'))}</p>
            <div class="steps">
              <div class="step"><div class="n">1</div><div><b>${esc(t('Turn the rover on'))}</b><span>${esc(t('Wait about 30 s for it to start up'))}</span></div></div>
              <div class="step"><div class="n">2</div><div>${step2()}</div></div>
              <div class="step"><div class="n">3</div><div><b>${esc(t('Stay close'))}</b><span>${esc(t('Within about 20 m works best'))}</span></div></div>
            </div>
          </div>
          <div class="btns">
            <button class="btn primary retry-btn" type="button"></button>
            ${wifi ? `<button class="btn ghost wifi-btn" type="button">${esc(t('Open Wi-Fi settings'))}</button>` : ''}
            <div class="retry num" aria-live="polite"></div>
            ${demoLink ? `<button class="demo-on" type="button"><span class="i">science</span>${esc(t('Demo: turn the connection back on'))}</button>` : ''}
          </div>
        </div>`;

      root.querySelector('.retry-btn').onclick = () => tryNow(root);
      const wb = root.querySelector('.wifi-btn');
      if (wb) wb.onclick = () => App.android?.openWifiSettings();
      const dl = root.querySelector('.demo-on');
      // The demo rover notices this setting on its next tick and reports
      // "connected"; the shell then leaves this screen on its own.
      if (dl) dl.onclick = () => Settings.set('demoOffline', false);

      // Countdown: every second, and a real try when it reaches 0, then start over.
      left = RETRY_EVERY;
      tryingUntil = 0;
      clearInterval(timer);
      timer = setInterval(() => {
        if (!root.isConnected) { clearInterval(timer); timer = null; return; } // screen was replaced
        if (Date.now() < tryingUntil) return; // wait while a try is in progress
        left -= 1;
        if (left <= 0) tryNow(root); else paint(root);
      }, 1000);
      paint(root);
    },

    leave() { clearInterval(timer); timer = null; },
  });
})();
