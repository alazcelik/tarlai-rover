// The app talks to "a rover" through this one object. Two kinds exist:
//   DemoRover - pretend rover inside the app (no hardware needed). Drives the field, takes
//               photos and soil readings, uses battery, can lose its connection.
//   RealRover - the real tarlAI rover over Wi-Fi (rover/main.py: WebSocket /ws + HTTP /api).
// Both give the same `state` and the same events, so the screens do not care which one it is.

class Emitter {
  constructor() { this.subs = {}; }
  on(ev, f) { (this.subs[ev] = this.subs[ev] || []).push(f); return () => this.subs[ev] = this.subs[ev].filter(g => g !== f); }
  emit(ev, data) { (this.subs[ev] || []).forEach(f => f(data)); }
}

const blankState = () => ({
  connected: false, kind: 'demo', battery: null, gps: null, signal: null, soil: null, soilAt: 0,
  pan: 0, tilt: -8, pos: { ...FIELD.start, heading: 0 }, mission: null, camera: true, canMission: true,
});

// ================================================================== demo rover
class DemoRover extends Emitter {
  constructor() {
    super();
    const saved = JSON.parse(localStorage.getItem('tarlai.demo') || '{}');
    this.state = { ...blankState(), kind: 'demo', connected: !Settings.get('demoOffline'),
      battery: saved.battery ?? 78, gps: 9, signal: 84, soil: saved.soil ?? 42, soilAt: saved.soilAt || Date.now() - 36e5 };
    this.last = performance.now();
    this.timer = setInterval(() => this.tick(), 200);
  }
  close() { clearInterval(this.timer); }
  persist() { localStorage.setItem('tarlai.demo', JSON.stringify({ battery: this.state.battery, soil: this.state.soil, soilAt: this.state.soilAt })); }
  speed() { return Settings.get('demoSpeed') || 1; }

  tick() {
    const now = performance.now(), dt = Math.min(1, (now - this.last) / 1000) * this.speed();
    this.last = now;
    const st = this.state;
    const wasConnected = st.connected;
    st.connected = !Settings.get('demoOffline');
    if (wasConnected !== st.connected) this.emit('connection', st.connected);
    // Satellites and Wi-Fi wander a little, like the real thing.
    if (Math.random() < .03) st.gps = clamp(st.gps + (Math.random() < .5 ? -1 : 1), 7, 12);
    st.signal = clamp(st.signal + (Math.random() - .5) * 3, 55, 96);
    const m = st.mission;
    if (m && st.connected) this.step(m, dt);
    // Camera head eases toward where it should look.
    // (When no mission is driving, the head stays wherever the user dragged it.)
    const look = m && m.stopLeft > 0 ? { pan: m.stopPan, tilt: -24 } : m && m.state === 'running' ? { pan: 0, tilt: -8 } : null;
    if (look) {
      st.pan += (look.pan - st.pan) * Math.min(1, dt * 1.5);
      st.tilt += (look.tilt - st.tilt) * Math.min(1, dt * 1.5);
    }
    this.emit('status', st);
  }

  step(m, dt) {
    const st = this.state, V = 0.3;        // 0.3 m/s, a slow and careful rover
    if (m.state === 'running') {
      if (m.stopLeft > 0) {                 // standing at a stop: photo + soil reading
        const before = m.stopLeft;
        m.stopLeft -= dt;
        if (before > 3 && m.stopLeft <= 3) this.snap(m);
        if (m.stopLeft <= 0) m.stopLeft = 0;
      } else {
        m.d = Math.min(FIELD.length, m.d + V * dt);
        st.battery = Math.max(0, st.battery - 0.2 * V * dt);
        const p = FIELD.at(m.d);
        st.pos = { x: p.x, y: p.y, heading: p.heading };
        m.row = p.row;
        if (m.d >= m.nextStop) {
          m.stopLeft = 6; m.stopPan = -55 - Math.round(Math.random() * 10);
          m.nextStop += m.every;
        }
        if (m.d >= FIELD.length) { this.setMission('returning', 'finished'); }
        else if (st.battery <= Settings.get('returnAt')) { this.setMission('returning', 'battery'); this.emit('notice', 'battery'); }
      }
    } else if (m.state === 'returning') {
      // Drive straight back to the start point.
      const dx = FIELD.start.x - st.pos.x, dy = FIELD.start.y - st.pos.y, dist = Math.hypot(dx, dy);
      const stepLen = Math.min(dist, 0.4 * dt);
      st.battery = Math.max(0, st.battery - 0.2 * stepLen);
      if (dist < 0.05) { st.pos = { ...FIELD.start, heading: 0 }; this.finish(); }
      else st.pos = { x: st.pos.x + dx / dist * stepLen, y: st.pos.y + dy / dist * stepLen, heading: Math.atan2(dy, dx) };
      m.homeLeft = dist;
    }
    if (Math.random() < .02) this.persist();
  }

  async snap(m) {
    const st = this.state, s = Sessions.get(m.sid);
    if (!s) return;
    const n = s.photos.length + 1, d = m.d, p = FIELD.at(d);
    const withSoil = Settings.get('soilEvery') === 'stop' || n % 2 === 1;
    const photo = { id: s.id + 'p' + n, n, t: Date.now(), d, x: p.x, y: p.y, row: p.row,
      soil: withSoil ? soilAt(p.x, p.y, 0) : null, pan: Math.round(st.pan), note: '', ...stockFor(d, m.seed) };
    if (withSoil) { st.soil = photo.soil; st.soilAt = Date.now(); }
    await Photos.prepare(photo);
    const r = Photos.result(photo);
    Object.assign(photo, { score: r.score, green: r.green, yellow: r.yellow, brown: r.brown, cls: r.cls });
    if (r.ai) { photo.ai = r.ai; if (typeof AI !== 'undefined' && AI.combine) photo.cls = AI.combine(photo.cls, r.ai); }
    const cur = Sessions.get(m.sid);
    cur.photos.push(photo); cur.dist = m.d;
    Sessions.update(cur);
    this.emit('photo', { session: cur, photo });
  }

  setMission(state, why) {
    const m = this.state.mission; if (!m) return;
    m.state = state; m.why = why;
    if (state === 'returning') { m.stopLeft = 0; m.homeLeft = Math.hypot(FIELD.start.x - this.state.pos.x, FIELD.start.y - this.state.pos.y); }
    const s = Sessions.get(m.sid);
    if (s) { s.status = state === 'returning' ? (why === 'finished' ? 'done' : 'stopped') : s.status; s.dist = m.d; Sessions.update(s); }
    this.emit('mission', m);
  }

  finish() {
    const m = this.state.mission; if (!m) return;
    const s = Sessions.get(m.sid);
    if (s) { s.end = Date.now(); s.dist = m.d; if (s.status === 'running') s.status = 'stopped'; Sessions.update(s); }
    m.state = 'done';
    this.persist();
    this.emit('mission', m);
    this.emit('notice', 'done');
  }

  // ---- commands from the screens
  startMission(name) {
    if (!this.state.connected) return { error: 'offline' };
    const every = Settings.get('photoEvery');
    const s = { id: 's' + Date.now(), name, start: Date.now(), end: 0, dist: 0, planned: FIELD.length,
      photoEvery: every, status: 'running', day: 0, photos: [] };
    Sessions.add(s);
    this.state.pos = { ...FIELD.start, heading: 0 };
    this.state.mission = { sid: s.id, state: 'running', d: 0, every, nextStop: every, stopLeft: 0, row: 1,
      seed: Date.now() % 100000, startedAt: Date.now() };
    this.emit('mission', this.state.mission);
    return { ok: true, session: s };
  }
  pause() { const m = this.state.mission; if (m && m.state === 'running') { m.state = 'paused'; this.emit('mission', m); } }
  resume() { const m = this.state.mission; if (m && (m.state === 'paused' || m.state === 'stopped')) { m.state = 'running'; this.emit('mission', m); } }
  comeBack() { const m = this.state.mission; if (m && ['running', 'paused', 'stopped'].includes(m.state)) this.setMission('returning', 'asked'); }
  emergencyStop() {
    const m = this.state.mission;
    if (m && m.state !== 'done') { m.state = 'stopped'; m.stopLeft = 0; this.emit('mission', m); }
    this.emit('notice', 'stopped');
  }
  clearMission() { this.state.mission = null; this.emit('mission', null); }
  look(pan, tilt) { this.state.pan = clamp(pan, -60, 60); this.state.tilt = clamp(tilt, -30, 30); }
  async readSoil() {
    if (!this.state.connected) throw new Error('offline');
    await new Promise(r => setTimeout(r, 1300));     // the probe warms up, then several samples are averaged
    this.state.soil = soilAt(this.state.pos.x, this.state.pos.y, 0) + Math.round(Math.random() * 4 - 2);
    this.state.soilAt = Date.now(); this.persist();
    return this.state.soil;
  }
  cameraUrl() { return null; }
  async fetchPhotos() { return []; }
  charge() { this.state.battery = 100; this.persist(); }
}

// ================================================================== real rover (rover/main.py)
class RealRover extends Emitter {
  constructor(address) {
    super();
    this.base = RealRover.baseUrl(address);
    this.state = { ...blankState(), kind: 'real', canMission: false };
    this.connect();
  }
  static baseUrl(a) {
    a = (a || '').trim().replace(/\/+$/, '');
    if (!/^https?:\/\//.test(a)) a = 'http://' + a;
    if (!/:\d+$/.test(a.replace(/^https?:\/\//, ''))) a += ':8000';
    return a;
  }
  connect() {
    clearTimeout(this.retry);
    try { this.ws = new WebSocket(this.base.replace(/^http/, 'ws') + '/ws'); } catch (e) { this.lost(); return; }
    this.ws.onopen = () => { this.state.connected = true; this.emit('connection', true); this.ping = setInterval(() => this.send({ type: 'ping' }), 1000); };
    this.ws.onmessage = e => {
      const msg = JSON.parse(e.data);
      if (msg.type !== 'status') return;
      const st = this.state;
      if (msg.soil) { st.soil = Math.round(msg.soil.percent); st.soilAt = msg.soil.time * 1000; }
      // Servo pulses (microseconds) to rough degrees: 1500 us = straight, +-1000 us = +-90 degrees.
      if (msg.servos) { st.pan = Math.round((msg.servos.pan - 1500) * 0.09); st.tilt = Math.round((msg.servos.tilt - 1500) * 0.09); }
      st.camera = !!msg.camera;
      st.signal = 80;            // the rover does not report Wi-Fi strength yet
      this.emit('status', st);
    };
    this.ws.onclose = () => this.lost();
    this.ws.onerror = () => { try { this.ws.close(); } catch (e) {} };
  }
  lost() {
    clearInterval(this.ping);
    if (this.state.connected) { this.state.connected = false; this.emit('connection', false); }
    this.emit('status', this.state);
    this.retry = setTimeout(() => this.connect(), 5000);
  }
  reconnect() { try { this.ws && this.ws.close(); } catch (e) {} this.connect(); }
  close() { clearTimeout(this.retry); clearInterval(this.ping); if (this.ws) { this.ws.onclose = null; this.ws.close(); } }
  send(o) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); }

  // Missions need GPS + autonomous driving on the rover; its software cannot do that yet.
  startMission() { return { error: 'no-missions' }; }
  pause() {} resume() {} comeBack() {} clearMission() {}
  emergencyStop() { this.send({ type: 'stop' }); this.emit('notice', 'stopped'); }
  look(pan, tilt) {
    this.state.pan = clamp(pan, -60, 60); this.state.tilt = clamp(tilt, -30, 30);
    this.send({ type: 'servo', name: 'pan', us: Math.round(1500 + this.state.pan / 0.09) });
    this.send({ type: 'servo', name: 'tilt', us: Math.round(1500 + this.state.tilt / 0.09) });
  }
  async readSoil() {
    const r = await fetch(this.base + '/api/soil', { method: 'POST' }).then(r => r.json());
    if (r.error) throw new Error(r.error);
    this.state.soil = Math.round(r.percent); this.state.soilAt = Date.now();
    return this.state.soil;
  }
  cameraUrl() { return this.base + '/stream.mjpg'; }
  async takePhoto() {
    const r = await fetch(this.base + '/api/photo', { method: 'POST' });
    const data = await r.json().catch(() => null);
    if (!r.ok || !data || data.error) throw new Error((data && data.error) || ('HTTP ' + r.status));
    if (!data.name) throw new Error('missing photo name');
    const info = data.info || data;
    const tRaw = info.taken_at ? new Date(info.taken_at).getTime() : Date.now();
    const t = Number.isFinite(tRaw) ? tRaw : Date.now();
    const sid = 'r' + new Date(new Date(t).toDateString()).getTime();
    const s = Sessions.get(sid) || {
      id: sid, name: 'From rover', start: t, end: t, dist: 0,
      planned: 0, photoEvery: 0, status: 'done', day: 0, photos: [], noMap: true,
    };
    const soilObj = info.soil;
    const soil = soilObj != null
      ? (typeof soilObj === 'number' ? Math.round(soilObj) : soilObj.percent != null ? Math.round(soilObj.percent) : null)
      : null;
    const pan = info.servos_us && info.servos_us.pan != null
      ? Math.round((info.servos_us.pan - 1500) * 0.09)
      : (this.state.pan != null ? Math.round(this.state.pan) : null);
    const photo = {
      id: sid + 'p' + data.name, name: data.name, n: s.photos.length + 1, t,
      d: 0, x: null, y: null, row: null, soil, pan, note: '',
      src: this.base + '/api/photos/' + encodeURIComponent(data.name),
    };
    s.photos.push(photo);
    s.start = Math.min(s.start || t, t);
    s.end = Math.max(s.end || t, t);
    try {
      await Photos.prepare(photo);
      const res = Photos.result(photo);
      if (res) {
        Object.assign(photo, { score: res.score, green: res.green, yellow: res.yellow, brown: res.brown, cls: res.cls });
        if (res.ai) {
          photo.ai = res.ai;
          if (typeof AI !== 'undefined' && AI.combine) photo.cls = AI.combine(photo.cls, res.ai);
        }
      }
    } catch (e) { console.warn('Photo prepare failed:', e); }
    Sessions.update(s);
    this.emit('photo', { session: s, photo });
    return { session: s, photo };
  }
  // Photos on the rover -> one session per day ("From rover · <date>").
  async fetchPhotos() {
    const list = await fetch(this.base + '/api/photos').then(r => r.json());
    const byDay = {};
    for (const it of list) {
      const t = it.info?.taken_at ? new Date(it.info.taken_at).getTime() : Date.now();
      const day = new Date(t).toDateString();
      (byDay[day] = byDay[day] || []).push({ it, t });
    }
    const sessions = [];
    for (const [day, items] of Object.entries(byDay)) {
      items.sort((a, b) => a.t - b.t);
      const id = 'r' + new Date(day).getTime();
      const s = Sessions.get(id) || { id, name: 'From rover', start: items[0].t, end: items[items.length - 1].t, dist: 0,
        planned: 0, photoEvery: 0, status: 'done', day: 0, photos: [], noMap: true };
      for (const { it, t } of items) {
        if (s.photos.some(p => p.name === it.name)) continue;
        const soil = it.info?.soil ? Math.round(it.info.soil.percent) : null;
        const pan = it.info?.servos_us ? Math.round((it.info.servos_us.pan - 1500) * 0.09) : null;
        s.photos.push({ id: id + 'p' + it.name, name: it.name, n: s.photos.length + 1, t, d: 0, x: null, y: null, row: null,
          soil, pan, note: '', src: this.base + '/api/photos/' + encodeURIComponent(it.name) });
      }
      s.end = Math.max(s.end, items[items.length - 1].t);
      await analyseSession(s);
      Sessions.update(s);
      sessions.push(s);
    }
    return sessions;
  }
  charge() {}
}

// ================================================================== the one rover the app uses
const Rover = (() => {
  let current = null;
  const bus = new Emitter();
  function make() {
    if (current) current.close();
    current = Settings.get('mode') === 'real' ? new RealRover(Settings.get('address')) : new DemoRover();
    ['status', 'photo', 'mission', 'notice', 'connection'].forEach(ev => current.on(ev, d => bus.emit(ev, d)));
    bus.emit('changed', current);
  }
  Settings.on(k => { if (k === 'mode' || k === 'address') make(); });
  return {
    start: make,
    get: () => current,
    get state() { return current.state; },
    on: (ev, f) => bus.on(ev, f),
  };
})();
