// Draws a field map (rows, plants, route, photo pins, rover) as an SVG string.
// Used by the phone (Field, Monitor, Home thumbnail) and the computer Studio.
//   FieldMap.svg(session, {orient:'landscape'|'portrait', mode:'leaf'|'soil'|'path',
//                          selected: photoId, live: true, compact: true, rover: {x,y,heading}})
// The colours are the same fixed hex values as the mockups, because base.css swaps exactly
// those values for darker ones in dark mode.
const FieldMap = (() => {
  let uid = 0;
  const LEAF = { ok: '#4C9A2A', mid: '#D99A1E', bad: '#A0582A', none: '#9AA39C' };

  // Soil % -> blue: dry = pale, wet = deep blue.
  function soilColour(v) {
    if (v == null) return '#9AA39C';
    const f = clamp((v - 10) / 55, 0, 1);
    const a = [214, 226, 243], b = [38, 84, 160];
    return 'rgb(' + a.map((c, i) => Math.round(c + (b[i] - c) * f)).join(',') + ')';
  }

  function svg(session, o = {}) {
    const id = 'fm' + (++uid);
    const portrait = o.orient === 'portrait', compact = !!o.compact, mode = o.mode || 'leaf';
    const S = compact ? 12 : 50, M = compact ? 4 : 28;              // pixels per metre, margin
    const vw = (portrait ? FIELD.H : FIELD.W) * S + 2 * M;
    const vh = (portrait ? FIELD.W : FIELD.H) * S + 2 * M;
    // metres -> picture. Portrait turns the field so rows run up-down (like the phone mockup).
    const P = (x, y) => portrait ? [M + y * S, M + (FIELD.W - x) * S] : [M + x * S, M + y * S];
    const f1 = n => Math.round(n * 10) / 10;
    const line = pts => pts.map((p, i) => (i ? 'L' : 'M') + P(p[0], p[1]).map(f1).join(' ')).join(' ');
    const angle = h => {                               // rover heading -> rotation of an up-pointing arrow
      const dx = Math.cos(h), dy = Math.sin(h);
      const [sx, sy] = portrait ? [dy, -dx] : [dx, dy];
      return Math.atan2(sy, sx) * 180 / Math.PI + 90;
    };

    let out = `<svg class="fmap" viewBox="0 0 ${f1(vw)} ${f1(vh)}" width="100%" height="100%" preserveAspectRatio="${o.slice ? 'xMidYMid slice' : 'xMidYMid meet'}" xmlns="http://www.w3.org/2000/svg">
<defs><pattern id="${id}s" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#E6DFCD"/><circle cx="2" cy="3" r=".8" fill="#D6CDB5"/><circle cx="6" cy="6.5" r=".7" fill="#D9D0B9"/></pattern>
<filter id="${id}h" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="0" dy="${compact ? 1 : 2}" stdDeviation="${compact ? 1 : 2.5}" flood-color="#14231A" flood-opacity=".25"/></filter></defs>
<rect width="100%" height="100%" fill="#EDE9DD"/>`;
    const [fx, fy] = P(0, portrait ? FIELD.H : 0);
    const fieldW = (portrait ? FIELD.H : FIELD.W) * S, fieldH = (portrait ? FIELD.W : FIELD.H) * S;
    out += `<rect x="${f1(portrait ? M : fx)}" y="${f1(portrait ? M : fy)}" width="${f1(fieldW)}" height="${f1(fieldH)}" rx="${compact ? 6 : 26}" fill="url(#${id}s)"/>`;

    // crop rows
    out += '<g fill="#B9D39A">';
    for (let i = 0; i < FIELD.ROWS; i++) {
      const y = FIELD.rowY(i), t = 0.24;
      const [ax, ay] = P(1.4, y - t), [bx, by] = P(10.6, y + t);
      const x = Math.min(ax, bx), yy = Math.min(ay, by), w = Math.abs(bx - ax), h = Math.abs(by - ay);
      out += `<rect x="${f1(x)}" y="${f1(yy)}" width="${f1(w)}" height="${f1(h)}" rx="${f1(Math.min(w, h) / 2)}"/>`;
    }
    out += '</g>';
    if (!compact) {                                  // individual plants along each row
      out += '<g fill="#A3C67F">';
      for (let i = 0; i < FIELD.ROWS; i++) for (let x = 1.65, k = 0; x < 10.5; x += 0.74, k++) {
        const [cx, cy] = P(x, FIELD.rowY(i));
        out += `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${(k + i) % 2 ? 8 : 9}"/>`;
      }
      out += '</g>';
    }

    // route
    const m = o.live ? Rover.state.mission : null;
    const sw = compact ? 2 : 3;
    if (!session.noMap) {
      const driven = m ? m.d : (session.dist || 0);
      if (o.live) {
        if (FIELD.length - driven > 0.05)
          out += `<path d="${line(FIELD.slice(driven, FIELD.length))}" fill="none" stroke="#14231A" stroke-width="${sw * .7}" stroke-dasharray="2 5" opacity=".35"/>`;
        if (driven > 0.05)
          out += `<path d="${line(FIELD.slice(0, driven))}" fill="none" stroke="#14231A" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" opacity=".8"/>`;
      } else if (mode === 'path') {
        if (FIELD.length - driven > 0.05)
          out += `<path d="${line(FIELD.slice(driven, FIELD.length))}" fill="none" stroke="#14231A" stroke-width="2" stroke-dasharray="2 5" opacity=".3"/>`;
        out += `<path d="${line(FIELD.slice(0, Math.max(driven, 0.1)))}" fill="none" stroke="#14231A" stroke-width="${sw + 1}" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>`;
        // little arrows showing the driving direction
        for (let d = 2; d < driven - 1; d += 4) {
          const a = FIELD.at(d), [ax, ay] = P(a.x, a.y);
          out += `<path d="M0 -4 L4 3 L0 1 L-4 3Z" fill="#14231A" transform="translate(${f1(ax)} ${f1(ay)}) rotate(${f1(angle(a.heading))})"/>`;
        }
      } else {
        out += `<path d="${line(FIELD.slice(0, Math.max(driven, 0.1)))}" fill="none" stroke="#14231A" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${compact ? '2 3' : '1 7'}" opacity=".55"/>`;
      }
      // start point
      const [sx, sy] = P(FIELD.start.x, FIELD.start.y);
      out += compact ? `<circle cx="${f1(sx)}" cy="${f1(sy)}" r="2.5" fill="#fff" stroke="#14231A" stroke-width="1.5"/>`
        : `<g transform="translate(${f1(sx)} ${f1(sy)})"><circle r="9" fill="#fff" filter="url(#${id}h)"/><circle r="4" fill="#14231A"/></g>`;
    }

    // photo pins
    if (mode !== 'path' || compact) {
      const r = compact ? 3.2 : 9, swp = compact ? 1.2 : 3;
      let sel = null;
      out += `<g filter="url(#${id}h)" stroke="#fff" stroke-width="${swp}">`;
      for (const p of session.photos) {
        if (p.x == null) continue;
        const [cx, cy] = P(p.x, p.y);
        const fill = mode === 'soil' ? soilColour(p.soil) : LEAF[p.cls || 'none'];
        if (p.id === o.selected) { sel = { cx, cy, fill, p }; continue; }
        out += `<g class="pin" data-pid="${p.id}"><circle cx="${f1(cx)}" cy="${f1(cy)}" r="${compact ? r : r + 9}" fill="transparent" stroke="none"/><circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${fill}"/></g>`;
      }
      out += '</g>';
      if (sel) out += `<g class="pin sel" data-pid="${sel.p.id}" transform="translate(${f1(sel.cx)} ${f1(sel.cy)})"><circle r="22" fill="${sel.fill}" opacity=".22"/><circle r="13" fill="${sel.fill}" stroke="#fff" stroke-width="4" filter="url(#${id}h)"/></g>`;
    }

    // rover
    const rv = o.rover || (o.live && m && m.state !== 'done' ? Rover.state.pos : null);
    if (rv && !session.noMap) {
      const [rx, ry] = P(rv.x, rv.y), rr = compact ? 5 : 16;
      out += `<g class="rover" transform="translate(${f1(rx)} ${f1(ry)})" filter="url(#${id}h)"><circle r="${rr}" fill="#14231A" stroke="#fff" stroke-width="${compact ? 1.5 : 2.5}"/><path d="M0 -8 L7 6 L0 2.5 L-7 6Z" fill="#B5D334" transform="rotate(${f1(angle(rv.heading || 0))}) scale(${rr / 16})"/></g>`;
    }

    // scale bar: 5 m
    if (!compact) {
      out += `<g transform="translate(${M + 4} ${f1(vh - 10)})" fill="#7C877F" font-family="Manrope, sans-serif" font-weight="700" font-size="12"><rect width="${5 * S}" height="3" rx="1.5" y="-4"/><text x="${5 * S + 6}" y="0">5 m</text></g>`;
    }
    return out + '</svg>';
  }

  return { svg, soilColour, LEAF };
})();
