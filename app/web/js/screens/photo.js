// Photo viewer: one photo in full detail.
// Top half: the picture on a dark background, with a Photo / Colour map / Compare switch.
// Bottom half: a scrolling card with the leaf score, colour split, facts, remarks, the user's note
// and earlier photos of the same spot. Swipe left/right (or the arrow buttons) for the next/previous photo.
(() => {
  // Remembered between photos, so swiping to the next photo keeps the same view.
  let mode = 'photo';          // 'photo' | 'map' | 'compare' | 'cutout'
  let split = 50;              // compare split position, % from the left
  let slideFrom = 0;           // -1 / 1: which side the new photo slides in from (0 = no animation)
  let token = 0;               // bumps on every render, so late async work for an old photo is ignored

  const CLS = {
    ok: { label: 'Healthy', cls: 'h-ok' },
    mid: { label: 'Check this plant', cls: 'h-mid' },
    bad: { label: 'Unhealthy', cls: 'h-bad' },
    none: { label: 'No plant found', cls: 'h-none' },
  };
  // Mission names from the demo history are translated; names the user typed are shown as typed.
  const sessName = s => (lang() === 'tr' && I18N_TR[s.name]) ? I18N_TR[s.name] : s.name;
  const shortDay = ms => new Date(ms).toLocaleDateString(locale(), { day: 'numeric', month: 'short' });
  const signed = v => (v < 0 ? '−' : '') + Math.abs(v);   // real minus sign reads better than "-"

  App.screen('photo', {
    nav: null,
    bars: { color: '#0E1511', dark: false },

    render(root, params) {
      const my = ++token;
      const s = Sessions.get(params && params.sid);
      const p = s && s.photos.find(q => q.id === params.pid);
      root.classList.add('scr-photo');

      if (!p) {   // deleted, or a link to a photo that no longer exists
        root.innerHTML = `
          <div class="ph-gone">
            <span class="i">hide_image</span>
            <b>${t('This photo is gone')}</b>
            <p>${t('It may have been deleted.')}</p>
            <button class="ph-btn" data-act="back"><span class="i">arrow_back</span>${t('Back')}</button>
          </div>`;
        $('[data-act=back]', root).onclick = () => App.back();
        return;
      }

      const idx = s.photos.indexOf(p);
      const prev = s.photos[idx - 1], next = s.photos[idx + 1];
      const slide = slideFrom; slideFrom = 0;

      root.innerHTML = `
        <div class="ph-stage m-${mode}" style="--split:${split}%">
          <img class="ph-bg" alt="">
          <img class="ph-a${slide ? ' slide' + (slide > 0 ? 'R' : 'L') : ''}" alt="">
          <div class="ph-b"><img alt=""></div>
          <div class="ph-split"><i><span class="i">code</span></i></div>
          <span class="ph-tag l">${t('Photo')}</span><span class="ph-tag r">${t('Colour map')}</span>
          <div class="ph-wait"><span class="i">progress_activity</span></div>

          <div class="ph-top">
            <button class="ph-glass ph-round" data-act="back" aria-label="${t('Back')}"><span class="i">arrow_back</span></button>
            <div class="ph-glass ph-title">
              <b>${t('Photo {n}', { n: p.n })}${p.row ? ' · ' + t('Row {n}', { n: p.row }) : ''}</b>
              <small class="num">${idx + 1} / ${s.photos.length}</small>
            </div>
            <button class="ph-glass ph-round" data-act="more" aria-label="${t('More')}"><span class="i">more_vert</span></button>
          </div>

          ${prev ? `<button class="ph-glass ph-round ph-arrow l" data-act="prev" aria-label="${t('Previous photo')}"><span class="i">chevron_left</span></button>` : ''}
          ${next ? `<button class="ph-glass ph-round ph-arrow r" data-act="next" aria-label="${t('Next photo')}"><span class="i">chevron_right</span></button>` : ''}

          <div class="ph-glass ph-tog" role="tablist">
            <button data-mode="photo" class="${mode === 'photo' ? 'on' : ''}"><span class="i">image</span>${t('Photo')}</button>
            <button data-mode="map" class="${mode === 'map' ? 'on' : ''}"><span class="i">palette</span>${t('Colour map')}</button>
            <button data-mode="compare" class="${mode === 'compare' ? 'on' : ''}"><span class="i">compare</span>${t('Compare')}</button>
            <button data-mode="cutout" class="${mode === 'cutout' ? 'on' : ''}"><span class="i">content_cut</span>${t('Leaf only')}</button>
          </div>
        </div>

        <div class="ph-card">
          <div class="ph-body">${t('Loading…')}</div>
        </div>`;

      const stage = $('.ph-stage', root);
      const go = (dir) => {
        const q = dir > 0 ? next : prev;
        if (!q) return;
        slideFrom = dir;
        App.replace('photo', { sid: s.id, pid: q.id });
      };

      // ---- buttons
      root.addEventListener('click', e => {
        const b = e.target.closest('[data-act],[data-mode],[data-go]');
        if (!b) return;
        if (b.dataset.mode) return setMode(b.dataset.mode);
        if (b.dataset.go) { const [sid, pid] = b.dataset.go.split('|'); return App.replace('photo', { sid, pid }); }
        const a = b.dataset.act;
        if (a === 'back') App.back();
        else if (a === 'more') more(s, p);
        else if (a === 'prev') go(-1);
        else if (a === 'next') go(1);
        else if (a === 'note') editNote(s, p, root);
      });

      // ---- pictures: the photo first, the colour map / leaf cut-out only once needed
      let mapLoaded = false, cutoutLoaded = false, origUrl = '', cutoutUrl = '';
      const showWait = on => stage.classList.toggle('loading', on);
      showWait(true);
      Photos.big(p).then(url => {
        if (my !== token) return;
        origUrl = url;
        $('.ph-a', root).src = url; $('.ph-bg', root).src = url;
        showWait(false);
        if (mode === 'map' || mode === 'compare') loadMap();
        else if (mode === 'cutout') loadCutout(false);
      }).catch(() => { if (my === token) { showWait(false); stage.classList.add('broken'); } });
      function loadMap() {
        if (mapLoaded) return;
        mapLoaded = true;
        showWait(true);
        // the colour map needs the analysis, so prepare first
        Photos.prepare(p).then(() => Photos.big(p, true)).then(url => {
          if (my !== token) return;
          $('.ph-b img', root).src = url;
          showWait(false);
        }).catch(() => my === token && showWait(false));
      }
      function loadCutout(fromTap) {
        if (cutoutUrl) { $('.ph-a', root).src = cutoutUrl; return; }
        if (cutoutLoaded) return;
        cutoutLoaded = true;
        showWait(true);
        Photos.prepare(p).then(() => Photos.cutout(p)).then(url => {
          if (my !== token) return;
          showWait(false);
          if (url) {
            cutoutUrl = url;
            if (mode === 'cutout') $('.ph-a', root).src = url;
          } else {
            if (origUrl && $('.ph-a', root).src !== origUrl) $('.ph-a', root).src = origUrl;
            if (fromTap) App.toast(t('Leaf cut-out not available'), { icon: 'content_cut' });
          }
        }).catch(() => {
          if (my !== token) return;
          showWait(false);
          if (origUrl && $('.ph-a', root).src !== origUrl) $('.ph-a', root).src = origUrl;
        });
      }
      function setMode(m) {
        mode = m;
        stage.className = stage.className.replace(/\bm-\w+/, 'm-' + m);
        $$('.ph-tog button', root).forEach(b => b.classList.toggle('on', b.dataset.mode === m));
        if (m === 'map' || m === 'compare') {
          if (origUrl && $('.ph-a', root).src !== origUrl) $('.ph-a', root).src = origUrl;
          loadMap();
        } else if (m === 'cutout') {
          loadCutout(true);
        } else if (origUrl && $('.ph-a', root).src !== origUrl) {
          $('.ph-a', root).src = origUrl;
        }
      }

      // ---- touch / mouse on the picture: drag the split in Compare, otherwise swipe to the next photo
      let start = null;
      stage.addEventListener('pointerdown', e => {
        if (e.target.closest('button, .ph-tog, .ph-top')) return;
        e.preventDefault();   // stops the browser starting an image drag, which would cancel the swipe
        start = { x: e.clientX, y: e.clientY, id: e.pointerId };
        stage.setPointerCapture(e.pointerId);
        if (mode === 'compare') moveSplit(e);
      });
      stage.addEventListener('pointermove', e => {
        if (!start || e.pointerId !== start.id) return;
        if (mode === 'compare') moveSplit(e);
      });
      const end = e => {
        if (!start || e.pointerId !== start.id) return;
        const dx = e.clientX - start.x, dy = e.clientY - start.y;
        start = null;
        // a clear sideways flick, not a wobbly tap
        if (mode !== 'compare' && Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) go(dx < 0 ? 1 : -1);
      };
      stage.addEventListener('pointerup', end);
      stage.addEventListener('pointercancel', () => { start = null; });
      function moveSplit(e) {
        // The colour map layer covers exactly the picture, so measure against the photo's box.
        const r = stage.getBoundingClientRect();
        split = clamp(Math.round((e.clientX - r.left) / r.width * 1000) / 10, 4, 96);
        stage.style.setProperty('--split', split + '%');
      }

      // ---- the numbers need the analysis of this mission (and of the earlier ones for "same spot")
      analyseSession(s).then(() => my === token && fillCard(root, s, p))
        .catch(() => my === token && fillCard(root, s, p));
    },

    leave() { token++; },
  });

  // ------------------------------------------------------------------ the card under the picture
  async function fillCard(root, s, p) {
    const my = token;
    const st = CLS[p.score == null ? 'none' : (p.cls || 'none')];
    const hasScore = p.score != null;
    const remarks = insight(s, p).map(r => t(r)).join(' ');
    const r = Photos.result(p);

    const body = $('.ph-body', root);
    body.innerHTML = `
      <section class="ph-sec ph-main">
        <div class="ph-head">
          <span class="ph-status ${st.cls}"><i class="dot ${st.cls}"></i>${t(st.label)}</span>
        </div>
        ${hasScore ? `
          <div class="ph-score"><b class="num">${p.score}</b><span>${t('/ 100 leaf health')}</span></div>
          <div class="ph-mix">
            <i style="width:${p.green}%;background:var(--leaf)"></i>
            <i style="width:${p.yellow}%;background:var(--amber)"></i>
            <i style="width:${p.brown}%;background:var(--brown)"></i>
          </div>
          <div class="ph-keys">
            <span><i class="dot h-ok"></i>${t('Green {pct}', { pct: p.green })}</span>
            <span><i class="dot h-mid"></i>${t('Yellow {pct}', { pct: p.yellow })}</span>
            <span><i class="dot h-bad"></i>${t('Brown {pct}', { pct: p.brown })}</span>
          </div>` : `
          <div class="ph-noplant">
            <span class="i">image_search</span>
            <div><b>${t('No plant found in this photo')}</b>
            <p>${t('The camera may have pointed at soil or sky. The soil reading below still counts.')}</p></div>
          </div>`}
      </section>

      ${typeof AI !== 'undefined' ? AI.cardHtml(p.ai, r && r.seg ? r.seg.coverage : null) : ''}

      <section class="ph-sec ph-facts">
        <div><span class="i">water_drop</span><small>${t('Soil')}</small><b class="num">${pct(p.soil)}</b></div>
        <div><span class="i">photo_camera</span><small>${t('Camera')}</small><b class="num">${p.pan != null ? t('Pan {n}°', { n: signed(p.pan) }) : '—'}</b></div>
        <div><span class="i">schedule</span><small>${t('Taken')}</small><b class="num">${fmtTime(p.t, true)}</b><em>${fmtDay(p.t)}</em></div>
        <div><span class="i">route</span><small>${t('Mission')}</small><b class="wrap">${esc(sessName(s))}</b><em>${p.d != null ? t('{n} m along the route', { n: Math.round(p.d) }) : ''}</em></div>
      </section>

      ${remarks ? `
      <section class="ph-insight">
        <span class="i">lightbulb</span>
        <p>${esc(remarks)}</p>
      </section>` : ''}

      <section class="ph-sec ph-mynote">
        <div class="ph-lab">${t('Your note')}</div>
        ${p.note ? `<p class="ph-notetext">${esc(p.note)}</p>` : `<p class="ph-notetext empty">${t('No note yet. Write what you saw, like "leaves chewed" or "watered today".')}</p>`}
        <button class="ph-btn" data-act="note"><span class="i">edit_note</span>${p.note ? t('Edit note') : t('Add note')}</button>
      </section>

      <section class="ph-sec ph-earlier">
        <div class="ph-lab">${t('Same spot, earlier')}</div>
        <div class="ph-strip"><span class="ph-mute">${t('Loading…')}</span></div>
      </section>

      <p class="ph-honest"><span class="i">info</span>${p.ai ? t('Colour check + AI guess, not a lab test.') : t('Colour estimate, not a disease diagnosis.')}</p>`;

    // ---- earlier photos of this spot (other missions, older than this photo)
    const earlier = sameSpot(p, s.id).filter(q => q.t < p.t).slice(-6);
    for (const q of earlier) {
      try {
        await Photos.prepare(q);
        const qr = Photos.result(q);
        if (qr) {
          Object.assign(q, { score: qr.score, cls: qr.cls });
          if (qr.ai) { q.ai = qr.ai; if (typeof AI !== 'undefined' && AI.combine) q.cls = AI.combine(q.cls, qr.ai); }
        }
      } catch (e) { /* a missing picture just shows without a thumbnail */ }
    }
    if (my !== token) return;
    const strip = $('.ph-strip', root);
    if (!earlier.length) {
      strip.innerHTML = `<div class="ph-first"><span class="i">flag</span>${t('First photo of this spot')}</div>`;
      return;
    }
    // newest first, then this photo at the end for comparison
    strip.innerHTML = earlier.slice().reverse().map(q => {
      const c = q.score == null ? 'h-none' : 'h-' + q.cls;
      return `<button class="ph-th" data-go="${esc(q.sid)}|${esc(q.id)}">
        <img src="${Photos.thumb(q)}" alt="">
        <span><i class="dot ${c}"></i><b class="num">${q.score ?? '—'}</b> · ${shortDay(q.t)}</span>
      </button>`;
    }).join('');
  }

  // ------------------------------------------------------------------ note, more menu
  async function editNote(s, p, root) {
    const v = await App.prompt(t('Your note'), p.note || '', t('Save'));
    if (v == null) return;
    p.note = v.trim();
    Sessions.update(s);
    App.toast(p.note ? t('Note saved') : t('Note removed'), { icon: 'edit_note', kind: 'ok' });
    if ($('.ph-body', root)) fillCard(root, s, p);
  }

  function shareText(s, p) {
    const bits = [t('Photo {n}', { n: p.n })];
    if (p.row) bits.push(t('Row {n}', { n: p.row }));
    bits.push(p.score != null ? t('leaf health {n}/100', { n: p.score }) : t('No plant found'));
    if (typeof AI !== 'undefined' && AI.sure(p.ai)) {
      bits.push(AI.label(p.ai) + ' ' + pct(Math.round(p.ai.conf * 100)));
    }
    if (p.soil != null) bits.push(t('soil {v}', { v: p.soil }));
    let text = 'tarlAI · ' + sessName(s) + ' · ' + bits.join(' · ');
    if (p.note) text += '\n' + p.note;
    return text;
  }

  function more(s, p) {
    const sheet = App.sheet(`
      <div class="ph-menu">
        <button data-m="map"><span class="i">map</span>${t('Show on map')}</button>
        <button data-m="share"><span class="i">ios_share</span>${t('Share')}</button>
        <button data-m="delete" class="bad"><span class="i">delete</span>${t('Delete photo')}</button>
      </div>`);
    sheet.addEventListener('click', async e => {
      const b = e.target.closest('[data-m]');
      if (!b) return;
      App.closeSheet();
      const m = b.dataset.m;
      if (m === 'map') App.go('field', { sid: s.id, pid: p.id });
      else if (m === 'share') {
        const text = shareText(s, p);
        try {
          if (App.android && App.android.share) App.android.share(text);
          else if (navigator.share) await navigator.share({ title: 'tarlAI', text });
          else { await navigator.clipboard.writeText(text); App.toast(t('Copied'), { icon: 'content_copy' }); }
        } catch (err) { /* the user closed the share window */ }
      } else if (m === 'delete') {
        const ok = await App.confirm(t('Delete this photo?'), t('It will be removed from this mission. This cannot be undone.'), t('Delete'), true);
        if (!ok) return;
        Sessions.removePhoto(s.id, p.id);
        App.toast(t('Photo deleted'), { icon: 'delete' });
        App.back();
      }
    });
  }
})();
