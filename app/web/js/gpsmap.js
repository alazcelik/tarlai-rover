// GPS MAP: the field drawn on a real map (Leaflet), with crop rows, the route, photo pins and the rover.
//
//   const m = GpsMap.mount(el, {session, live, interactive, height, satellite, onPin, coords});
//   m.update();        // call at most ~1x a second: moves the rover, extends the driven path
//   m.setSession(s);   // show another session (or null = only the field)
//   m.destroy();       // before throwing the element away
//   GpsMap.formatLatLon([lat, lon]) -> "37.94215° N, 32.55870° E"
//
// Everything is measured in field metres (like FieldMap) and turned into lat/lon with FIELD_GEO.toLatLon.
//
// WHY a drawn background as well as map tiles: in the field the phone is on the rover's own Wi-Fi,
// which has no internet, so map pictures (tiles) can't load. Then we hide the tiles and show a
// paper-coloured "land" with furrows, plus a small "Map offline" chip. The field itself is always ours,
// so it looks right either way.
//
// Tiles: OpenStreetMap only. Its tile policy allows light use like this (a few tiles per view, the
// browser's own User-Agent, attribution shown). The `satellite` option is accepted but ignored for now:
// Esri World Imagery needs an ArcGIS account/API key for use inside apps, so we don't use it without one.
const GpsMap = (() => {
  const OSM = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  const NO_TILES_AFTER = 7000;     // ms without any tile loading -> assume no internet
  let uid = 0;

  // Pin colours: the same as FieldMap, so the two maps match.
  const LEAF = (typeof FieldMap !== 'undefined' && FieldMap.LEAF) || { ok: '#4C9A2A', mid: '#D99A1E', bad: '#A0582A', none: '#9AA39C' };

  const ll = (x, y) => FIELD_GEO.toLatLon(x, y);
  const lls = pts => pts.map(p => ll(p[0], p[1]));

  // "37.94215° N, 32.55870° E" (S / W for negative numbers). Letters go through t() for Turkish.
  function formatLatLon(p) {
    if (!p || p[0] == null) return '';
    const [lat, lon] = p;
    const a = t(lat >= 0 ? '{v}° N' : '{v}° S', { v: Math.abs(lat).toFixed(5) });
    const b = t(lon >= 0 ? '{v}° E' : '{v}° W', { v: Math.abs(lon).toFixed(5) });
    return a + ', ' + b;
  }

  // A rounded rectangle (x0,y0)-(x1,y1) with corner radius r, as a list of points in metres.
  // Used for the field edge and (with r = half the height) for the capsule-shaped crop rows.
  function roundRect(x0, y0, x1, y1, r) {
    const out = [], corners = [[x1 - r, y0 + r, -90], [x1 - r, y1 - r, 0], [x0 + r, y1 - r, 90], [x0 + r, y0 + r, 180]];
    for (const [cx, cy, a0] of corners)
      for (let k = 0; k <= 6; k++) {
        const a = (a0 + 15 * k) * Math.PI / 180;
        out.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
      }
    return out;
  }

  // Turn a heading in field metres into a screen angle
  // (degrees, 0 = up), using two nearby points projected onto the map.
  function screenAngle(map, x, y, h) {
    const a = map.latLngToContainerPoint(ll(x, y));
    const b = map.latLngToContainerPoint(ll(x + Math.cos(h), y + Math.sin(h)));
    return Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI + 90;
  }

  function mount(el, opts = {}) {
    const o = Object.assign({ live: false, interactive: true, height: null, satellite: false, onPin: null, fitPadding: null, followBtn: false }, opts);
    const showCoords = o.coords != null ? o.coords : o.interactive;
    const id = 'gm' + (++uid);
    let session = o.session || null;

    if (typeof L === 'undefined') {           // Leaflet missing: say so instead of crashing the screen
      el.innerHTML = `<div class="gpsmap gm-off gm-nolib"${o.height ? ` style="height:${o.height}px"` : ''}></div>`;
      return { update() {}, setSession() {}, setFitPadding() {}, fit() {}, destroy() { el.innerHTML = ''; }, map: null };
    }

    // ---- the box ----
    const box = document.createElement('div');
    box.className = 'gpsmap' + (o.interactive ? '' : ' gm-static');
    if (o.height) box.style.height = o.height + 'px';
    box.innerHTML = `<div class="gm-map"></div>
      <div class="gm-chip gm-offchip"><span class="i">cloud_off</span>${esc(t('Map offline'))}</div>
      ${showCoords ? '<div class="gm-chip gm-coords num"></div>' : ''}
      ${o.interactive ? `<div class="gm-ctl">
        <button type="button" data-z="in" aria-label="${esc(t('Zoom in'))}"><span class="i">add</span></button>
        <button type="button" data-z="out" aria-label="${esc(t('Zoom out'))}"><span class="i">remove</span></button>
        ${o.followBtn ? `<button type="button" data-z="follow" aria-label="${esc(t('Follow the rover'))}"><span class="i">my_location</span></button>` : ''}
        <button type="button" data-z="fit" aria-label="${esc(t('Show whole field'))}"><span class="i">center_focus_strong</span></button>
      </div>` : ''}`;
    el.appendChild(box);
    const mapEl = box.querySelector('.gm-map');

    const map = L.map(mapEl, {
      zoomControl: false,              // our own round buttons instead
      attributionControl: true,
      zoomSnap: 0.25, zoomDelta: 0.5,
      minZoom: 15, maxZoom: 23,
      dragging: o.interactive, touchZoom: o.interactive, scrollWheelZoom: o.interactive,
      doubleClickZoom: o.interactive, boxZoom: false, keyboard: o.interactive, tap: false,
      renderer: L.svg({ padding: 0.5 }),
      fadeAnimation: true, zoomAnimation: true,
    });
    // Inside the Android app a tapped link would open INSIDE the app's WebView and leave the app,
    // so there the attribution is plain text. In a browser it links to the OSM copyright page.
    const inApp = !!window.Android;
    map.attributionControl.setPrefix(false);
    const attrib = inApp ? '© OpenStreetMap contributors'
      : '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors';

    // ---- view: fit the field first (Leaflet only draws layers once the map has a view) ----
    const W = FIELD.W, H = FIELD.H;
    const fieldBounds = L.latLngBounds(lls([[0, 0], [W, 0], [W, H], [0, H]]));
    const pad = o.interactive ? 22 : 14;
    // Once the user has zoomed or dragged, we stop re-fitting the view on resize.
    let userMoved = false, fitting = false, following = false, autoPanning = false;
    let fitPadding = o.fitPadding || null;
    const followEl = box.querySelector('[data-z="follow"]');
    function setFollow(on) { following = !!on; if (followEl) followEl.classList.toggle('on', following); }
    function refit(animate) {
      fitting = true;
      if (fitPadding) {
        map.fitBounds(fieldBounds, {
          paddingTopLeft: [fitPadding.left ?? pad, fitPadding.top ?? pad],
          paddingBottomRight: [fitPadding.right ?? pad, fitPadding.bottom ?? pad],
          animate: !!animate,
        });
      } else {
        map.fitBounds(fieldBounds, { padding: [pad, pad], animate: !!animate });
      }
      fitting = false;
    }
    map.on('dragstart', () => {
      if (fitting || autoPanning) return;
      userMoved = true;
      if (following) setFollow(false);
    });
    map.on('zoomstart', () => {
      if (!fitting && !autoPanning) userMoved = true;
    });
    refit();

    // ---- tiles + "are we online?" ----
    // maxNativeZoom 19: OSM has no tiles closer than that; Leaflet enlarges zoom-19 tiles for us.
    const tiles = L.tileLayer(OSM, { maxNativeZoom: 19, maxZoom: 23, attribution: attrib, className: 'gm-tiles', crossOrigin: false });
    let offTimer = 0, retryTimer = 0;
    const anyTile = () => !!box.querySelector('.gm-tiles img.leaflet-tile-loaded');
    function setOffline(off) {
      box.classList.toggle('gm-off', off);
      clearInterval(retryTimer);
      // While offline, try again now and then (the phone may get internet back).
      if (off) retryTimer = setInterval(() => { if (navigator.onLine !== false) tiles.redraw(); }, 30000);
    }
    tiles.on('tileload', () => { clearTimeout(offTimer); setOffline(false); });
    tiles.on('tileerror', () => { if (!anyTile()) setOffline(true); });
    tiles.on('loading', () => {
      clearTimeout(offTimer);
      // No internet often means requests just hang instead of failing, so also give up after a while.
      offTimer = setTimeout(() => { if (!anyTile()) setOffline(true); }, NO_TILES_AFTER);
    });
    tiles.on('load', () => clearTimeout(offTimer));
    if (navigator.onLine === false) setOffline(true);
    const onOnline = () => tiles.redraw();
    const onOffline = () => setOffline(true);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    tiles.addTo(map);

    // ---- the drawn layers (bottom to top) ----
    const P = (cls, extra) => Object.assign({ className: cls, interactive: false, stroke: false, fill: true }, extra);
    // A big patch of "land" around the field: only visible when the tiles are hidden (offline).
    L.polygon(lls(roundRect(-90, -70, W + 90, H + 70, 0.1)), P('gm-land')).addTo(map);
    L.polygon(lls(roundRect(0, 0, W, H, 0.55)), P('gm-field', { stroke: true, weight: 1.5 })).addTo(map);
    for (let i = 0; i < FIELD.ROWS; i++) {
      const y = FIELD.rowY(i), r = 0.24;
      L.polygon(lls(roundRect(1.4, y - r, 10.6, y + r, r)), P('gm-row')).addTo(map);
    }
    // Furrow texture for the offline land: an SVG pattern added to Leaflet's own <svg>.
    const svgEl = box.querySelector('.leaflet-overlay-pane svg');
    if (svgEl) {
      const NS = 'http://www.w3.org/2000/svg';
      const defs = document.createElementNS(NS, 'defs');
      defs.innerHTML = `<pattern id="${id}t" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-12)">
        <rect width="14" height="14" class="gm-tex-bg"/><rect y="6" width="14" height="1.6" class="gm-tex-line"/>
        <circle cx="4" cy="2.5" r=".9" class="gm-tex-dot"/><circle cx="11" cy="11" r=".8" class="gm-tex-dot"/></pattern>`;
      svgEl.insertBefore(defs, svgEl.firstChild);
      const land = box.querySelector('path.gm-land');
      if (land) land.style.fill = `url(#${id}t)`;
    }

    const routeGroup = L.layerGroup().addTo(map);   // planned + driven path, start point
    const pinGroup = L.layerGroup().addTo(map);
    let planned = null, driven = null, pinCount = -1, lastD = -1;

    function drivenDist() {
      const m = o.live && Rover.get() ? Rover.state.mission : null;
      if (m && (!session || m.sid === session.id || !session.id)) return m.d || 0;
      return session ? (session.dist || 0) : 0;
    }

    function drawRoute() {
      routeGroup.clearLayers();
      planned = driven = null; lastD = -1;
      if (session && session.noMap) return;
      if (session || o.live) {
        planned = L.polyline([], { className: 'gm-planned', interactive: false, weight: 2, dashArray: '2 6', lineCap: 'round' }).addTo(routeGroup);
        driven = L.polyline([], { className: 'gm-driven', interactive: false, weight: 3.5, lineCap: 'round', lineJoin: 'round' }).addTo(routeGroup);
      }
      const s = ll(FIELD.start.x, FIELD.start.y);
      L.circleMarker(s, { className: 'gm-start', radius: 7, weight: 0, fillOpacity: 1, interactive: false }).addTo(routeGroup);
      L.circleMarker(s, { className: 'gm-start-dot', radius: 3, weight: 0, fillOpacity: 1, interactive: false }).addTo(routeGroup);
      updateRoute();
    }
    function updateRoute() {
      if (!driven) return;
      const d = drivenDist();
      if (Math.abs(d - lastD) < 0.02) return;      // nothing new: skip the work
      lastD = d;
      driven.setLatLngs(d > 0.05 ? lls(FIELD.slice(0, d)) : []);
      // The dashed "still to drive" part only makes sense while a mission is live.
      planned.setLatLngs(o.live && FIELD.length - d > 0.05 ? lls(FIELD.slice(d, FIELD.length)) : []);
    }

    function drawPins() {
      pinGroup.clearLayers();
      const photos = session && !session.noMap ? session.photos || [] : [];
      pinCount = photos.length;
      for (const p of photos) {
        if (p.x == null) continue;
        const at = ll(p.x, p.y), cls = p.cls || 'none';
        L.circleMarker(at, { className: 'gm-pin gm-' + cls, radius: o.interactive ? 7 : 5.5, weight: o.interactive ? 2.5 : 2,
          color: '#fff', fillColor: LEAF[cls] || LEAF.none, fillOpacity: 1, interactive: false }).addTo(pinGroup);
        if (o.onPin) {                       // a bigger invisible circle on top, so a finger can hit it
          const hit = L.circleMarker(at, { className: 'gm-hit', radius: 16, stroke: false, fillOpacity: 0 }).addTo(pinGroup);
          hit.on('click', e => { L.DomEvent.stop(e); o.onPin(p); });
        }
      }
    }

    // ---- the rover: dark circle with a sprout-green arrow, like on FieldMap ----
    const roverIcon = L.divIcon({ className: 'gm-rover', iconSize: [34, 34], iconAnchor: [17, 17],
      html: `<i class="gm-pulse"></i><svg viewBox="-17 -17 34 34" width="34" height="34"><circle r="14" class="gm-rv-body"/>
        <path class="gm-rv-arrow" d="M0 -8 L7 6 L0 2.5 L-7 6Z"/></svg>` });
    let rover = null;
    function updateRover() {
      const st = o.live && Rover.get() ? Rover.state : null;
      const m = st && st.mission;
      const show = st && st.connected && st.pos && !(session && session.noMap) && !(m && m.state === 'done');
      if (!show) { if (rover) { rover.remove(); rover = null; } return; }
      const pos = st.pos, at = ll(pos.x, pos.y);
      if (!rover) rover = L.marker(at, { icon: roverIcon, interactive: false, keyboard: false, zIndexOffset: 1000 }).addTo(map);
      else rover.setLatLng(at);
      const elr = rover.getElement();
      if (elr) {
        elr.classList.toggle('gm-moving', !!(m && m.state === 'running'));
        const svgR = elr.querySelector('svg');
        svgR.style.transform = `rotate(${screenAngle(map, pos.x, pos.y, pos.heading || 0).toFixed(1)}deg)`;
      }
      if (following && show) {
        autoPanning = true;
        map.panTo(at, { animate: true, duration: 0.45 });
        setTimeout(() => { autoPanning = false; }, 500);
      }
    }

    // ---- coordinates chip: where the rover is (live) or the field corner ----
    const coordsEl = box.querySelector('.gm-coords');
    function updateCoords() {
      if (!coordsEl) return;
      const st = o.live && Rover.get() ? Rover.state : null;
      const p = st && st.connected && st.pos ? ll(st.pos.x, st.pos.y) : ll(W / 2, H / 2);
      const txt = formatLatLon(p);
      if (coordsEl.textContent !== txt) coordsEl.textContent = txt;
    }

    // The map's size can change (screen rotates, card appears) - Leaflet must be told.
    let ro = null;
    if (window.ResizeObserver) {
      ro = new ResizeObserver(() => { map.invalidateSize(false); if (!userMoved && !following) refit(); });
      ro.observe(box);
    }
    map.on('zoomend', () => updateRover());

    if (o.interactive) box.querySelector('.gm-ctl').addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.z === 'in') map.zoomIn();
      else if (b.dataset.z === 'out') map.zoomOut();
      else if (b.dataset.z === 'follow') {
        setFollow(!following);
        if (following) {
          const st = o.live && Rover.get() ? Rover.state : null;
          const pos = st && st.connected && st.pos ? st.pos : null;
          if (pos) {
            autoPanning = true;
            userMoved = true;
            map.setView(ll(pos.x, pos.y), Math.max(map.getZoom(), 20), { animate: true });
            map.once('moveend', () => { autoPanning = false; });
            setTimeout(() => { autoPanning = false; }, 600);
          }
        }
      } else {
        setFollow(false);
        userMoved = false;
        refit(true);
      }
    });
    // Leaflet must not see clicks on our buttons/chips as map clicks or drags.
    box.querySelectorAll('.gm-ctl, .gm-chip').forEach(n => { L.DomEvent.disableClickPropagation(n); L.DomEvent.disableScrollPropagation(n); });

    function update() {
      if (session && (session.photos || []).length !== pinCount) drawPins();
      updateRoute();
      updateRover();
      updateCoords();
    }
    function setSession(s) {
      session = s || null;
      drawRoute();
      drawPins();
      updateRover();
      updateCoords();
    }
    setSession(session);

    return {
      map,
      update,
      setSession,
      setFitPadding(fp) {
        fitPadding = fp || null;
        if (!userMoved && !following) refit(false);
      },
      fit: () => { setFollow(false); userMoved = false; refit(true); },
      destroy() {
        clearTimeout(offTimer); clearInterval(retryTimer);
        window.removeEventListener('online', onOnline);
        window.removeEventListener('offline', onOffline);
        if (ro) ro.disconnect();
        map.remove();
        box.remove();
      },
    };
  }

  return { mount, formatLatLon };
})();
