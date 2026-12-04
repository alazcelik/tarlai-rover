// tarlAI rover phone page.
// Driving, servos and STOP go over one WebSocket (fast, small messages).
// Photos and soil readings use plain HTTP requests (one-off actions).

const $ = (id) => document.getElementById(id);

let socket = null;
let speed = 0.6;          // 0..1, from the speed slider
let driveTimer = null;    // repeats the drive command while a button is held
let cameraOk = false;

// ------------------------------------------------------------------ WebSocket

function connect() {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${location.host}/ws`);

  socket.onopen = () => setLink(true);
  socket.onclose = () => {
    setLink(false);
    stopDriving();
    // Try again in a second (Wi-Fi blip, rover restarting...).
    setTimeout(connect, 1000);
  };
  socket.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === "status") showStatus(msg);
    if (msg.type === "error") flash(msg.message);
  };
}

function send(message) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify(message));
  }
}

function setLink(ok) {
  $("link").textContent = ok ? "connected" : "disconnected";
  $("link").className = "pill " + (ok ? "ok" : "bad");
}

function flash(text) {
  $("photo-msg").textContent = text;
}

// ------------------------------------------------------------------ status from the rover

function showStatus(s) {
  $("tracks").textContent = `L ${Math.round(s.left * 100)} / R ${Math.round(s.right * 100)}`;
  $("driver").textContent = s.someone_else_driving ? "(another phone is driving)" : "";
  $("lift-state").textContent = `(${s.lift})`;
  if (s.soil) showSoil(s.soil);

  // Only move the sliders if the user is not touching them right now.
  for (const name of ["pan", "tilt"]) {
    const slider = $(name);
    if (document.activeElement !== slider && s.servos[name] !== undefined) {
      slider.value = s.servos[name];
      $(name + "-out").textContent = `${s.servos[name]} µs`;
    }
  }

  if (s.camera && !cameraOk) startVideo();
  if (!s.camera) {
    // Hide the empty picture so the message underneath can be seen.
    $("video").style.display = "none";
    $("video-msg").hidden = false;
    $("video-msg").textContent = "Camera not available: " + (s.camera_error || "unknown error");
  }
}

// ------------------------------------------------------------------ video

function startVideo() {
  cameraOk = true;
  $("video-msg").hidden = true;
  $("video").style.display = "";
  // Adding the time stops the browser from reusing an old, dead connection.
  $("video").src = "/stream.mjpg?t=" + Date.now();
}

$("video").onerror = () => {
  cameraOk = false;
  setTimeout(startVideo, 3000);
};

// ------------------------------------------------------------------ driving

function startDriving(button) {
  const throttle = Number(button.dataset.throttle);
  const turn = Number(button.dataset.turn);
  stopDriving();
  button.classList.add("held");
  const tick = () => send({ type: "drive", throttle, turn, speed });
  tick();
  // Repeat every 100 ms. The rover stops on its own if these stop arriving
  // for 0.5 s, so a dropped connection can never leave it driving.
  driveTimer = setInterval(tick, 100);
}

function stopDriving() {
  if (driveTimer) {
    clearInterval(driveTimer);
    driveTimer = null;
    send({ type: "stop" });
  }
  document.querySelectorAll(".drive.held").forEach((b) => b.classList.remove("held"));
}

document.querySelectorAll(".drive").forEach((button) => {
  // Pointer events cover both touch and mouse.
  button.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    button.setPointerCapture(e.pointerId);
    startDriving(button);
  });
  // Any way the finger can leave the button counts as "let go".
  for (const ev of ["pointerup", "pointercancel", "lostpointercapture"]) {
    button.addEventListener(ev, stopDriving);
  }
  button.addEventListener("contextmenu", (e) => e.preventDefault());
});

// Switching apps or locking the phone must also stop the rover.
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopDriving();
});
window.addEventListener("blur", stopDriving);

$("stop").addEventListener("click", () => {
  stopDriving();
  send({ type: "stop" });
});

$("speed").addEventListener("input", () => {
  speed = Number($("speed").value) / 100;
  $("speed-out").textContent = $("speed").value;
});

// ------------------------------------------------------------------ servos

function sliderSender(name) {
  // Sliders fire many events per second; send at most one every 100 ms.
  let last = 0;
  let pending = null;
  return () => {
    const us = Number($(name).value);
    $(name + "-out").textContent = `${us} µs`;
    clearTimeout(pending);
    const now = Date.now();
    if (now - last > 100) {
      last = now;
      send({ type: "servo", name, us });
    } else {
      // Make sure the final position is always sent.
      pending = setTimeout(() => send({ type: "servo", name, us }), 120);
    }
  };
}
$("pan").addEventListener("input", sliderSender("pan"));
$("tilt").addEventListener("input", sliderSender("tilt"));
$("center").addEventListener("click", () => send({ type: "center" }));
$("lift-up").addEventListener("click", () => send({ type: "lift", position: "up" }));
$("lift-down").addEventListener("click", () => send({ type: "lift", position: "down" }));

// ------------------------------------------------------------------ soil

function showSoil(reading) {
  $("soil-out").textContent = `${reading.percent} %  (${reading.volts} V)`;
}

$("soil").addEventListener("click", async () => {
  $("soil").disabled = true;
  $("soil-out").textContent = "reading…";
  try {
    const res = await fetch("/api/soil", { method: "POST" });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    showSoil(data);
  } catch (err) {
    $("soil-out").textContent = "Error: " + err.message;
  }
  $("soil").disabled = false;
});

// ------------------------------------------------------------------ photos

$("photo").addEventListener("click", async () => {
  stopDriving();
  $("photo").disabled = true;
  flash("Taking photo… (the live view pauses for a moment)");
  try {
    const res = await fetch("/api/photo", { method: "POST" });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    flash("Saved " + data.name);
    loadGallery();
  } catch (err) {
    flash("Photo failed: " + err.message);
  }
  $("photo").disabled = false;
});

async function loadGallery() {
  const res = await fetch("/api/photos");
  const photos = await res.json();
  $("photo-count").textContent = `(${photos.length})`;
  const gallery = $("gallery");
  gallery.replaceChildren();

  for (const p of photos) {
    const url = "/api/photos/" + encodeURIComponent(p.name);
    const card = document.createElement("div");
    card.className = "photo";

    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    const img = document.createElement("img");
    img.loading = "lazy";
    img.src = p.has_thumb ? url + "?thumb=1" : url;
    img.alt = p.name;
    link.append(img);

    const meta = document.createElement("div");
    meta.className = "meta";
    const soil = p.info && p.info.soil ? ` · soil ${p.info.soil.percent}%` : "";
    meta.textContent = p.name.replace(".jpg", "") + soil;

    const row = document.createElement("div");
    row.className = "row";
    const download = document.createElement("a");
    download.className = "button";
    download.href = url + "?download=1";
    download.textContent = "Download";
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.addEventListener("click", async () => {
      if (!confirm(`Delete ${p.name}? This cannot be undone.`)) return;
      await fetch(url, { method: "DELETE" });
      loadGallery();
    });
    row.append(download, del);

    card.append(link, meta, row);
    gallery.append(card);
  }
}
$("refresh").addEventListener("click", loadGallery);

// ------------------------------------------------------------------ start

async function init() {
  const cfg = await (await fetch("/api/config")).json();
  speed = cfg.default_speed;
  $("speed").value = Math.round(speed * 100);
  $("speed-out").textContent = $("speed").value;
  for (const name of ["pan", "tilt"]) {
    $(name).min = cfg[name].min;
    $(name).max = cfg[name].max;
    $(name).value = cfg[name].center;
    $(name + "-out").textContent = `${cfg[name].center} µs`;
  }
  connect();
  loadGallery();
}
init();
