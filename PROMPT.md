# Build prompt: tarlAI farm rover – manual control + leaf health checker

Paste everything below this line into Claude Code, run from the project folder (the one that holds `CLAUDE.md`).

---

## What this project is

tarlAI is a small tracked **farming rover**. It drives around a farm, and an operator steers it, points its
camera at plant leaves, and takes photos. Those photos are then checked on a **separate computer** to estimate
how healthy each leaf is.

All hardware, wiring, pin numbers, power limits and code-organisation rules are in `CLAUDE.md`. Read it first and
follow it exactly – the board is already soldered, so the code must match it, not the other way round.

One part is not in `CLAUDE.md` yet: a **Raspberry Pi Camera Module V2.1** (Sony IMX219) connected to the Pi Zero 2 W's
CSI camera connector with the narrow 22-pin ribbon cable. It uses no GPIO pins. Add a short "Camera" section to
`CLAUDE.md` that describes it.

## Ground rules for this version

- **Everything is manual.** No autonomous driving, no automatic photos, no automatic analysis. Nothing happens unless
  the operator presses a button.
- **Keep it simple and beginner-readable** (see `CLAUDE.md`). Pick boring, well-documented libraries. Comments explain
  *why*.
- **No computer vision on the Pi.** The Pi only drives, moves servos, reads the soil sensor, streams video and saves
  photos. All leaf analysis runs on the computer.
- The Pi Zero 2 W has 4 slow cores and **512 MB RAM**. Keep the Pi software light.

There are two programs: **(A) the rover program on the Pi** and **(B) the leaf analysis program on the computer.**

---

## Part A – Rover program (Raspberry Pi)

### Control link

The long-term plan is a WebRTC ("RTC") link over the Pi's own Wi-Fi. **For now, build a plain web server instead**:
the Pi joins the same Wi-Fi network as my phone, and I open `http://<pi-hostname>.local:8000` in my phone's browser to
control it.

- Use a small Python web server (Flask or FastAPI/uvicorn – choose one and say why). Controls go over a
  **WebSocket** so that driving feels responsive. Plain HTTP endpoints are fine for one-off actions such as "take photo".
- Keep the control code separate from the web code (for example a `RoverController` class the web layer calls), so a
  WebRTC data channel can replace the WebSocket later without changing the hardware code. Write a short note on how
  that swap would work, but **do not build WebRTC now**.
- No login is needed for this test version (it is only on my own Wi-Fi), but the README must say so clearly.

### Phone web page (one page, works well in portrait on a phone)

1. **Live camera view** – a low-resolution MJPEG stream (about 640x480 at 10–15 fps) so the Pi Zero is not overloaded.
2. **Drive controls** – a hold-to-drive D-pad (forward / back / left / right / spin), plus a speed slider. The rover moves
   **only while a button is held**, and stops the moment it is released or the touch is cancelled.
3. **Pan / tilt** – sliders or step buttons for the camera head, plus a "centre" button.
4. **Lift** – two buttons: UP and DOWN (`LIFT_UP_US` / `LIFT_DOWN_US`).
5. **Take photo** – captures a **full-resolution** still (the V2.1 is 3280x2464) and saves it on the Pi. While the photo
   is taken the stream may pause briefly; that is fine.
6. **Read soil** – one button that does a single soil reading (power on GPIO21 → wait → average samples → power off)
   and shows volts and %.
7. **Photo gallery** – thumbnails of saved photos, each with download and delete buttons, plus a
   "download all as .zip" button.
8. **Big red STOP** button, always visible.
9. A small status line: connected / disconnected, current speed, latest soil reading.

### Saving photos

- Save to `~/tarlai/photos/` as JPEG, named with date and time, for example `2026-11-17_14-32-05.jpg`.
- Next to each photo, save a small `.json` file with: timestamp, pan/tilt/lift positions, and the last soil reading
  (if one was taken in the last few minutes). The computer program will show this information.
- Provide a simple JSON API so the computer program can fetch photos: `GET /api/photos` (list) and
  `GET /api/photos/<name>` (file).

### Camera

- Use `picamera2` (`sudo apt install python3-picamera2`). The old `picamera` library does not work on current Raspberry
  Pi OS.
- Run one camera object for both the stream and stills (switch modes when capturing, or use a still configuration with
  a low-resolution stream). Explain the choice in comments.
- Add `tests/camera_check.py`: takes one photo, saves it, and prints its size. Also tell me how to check the camera with
  `rpicam-hello --list-cameras`.

### Safety (must do – see `CLAUDE.md`)

- Motor duty is **never above 70 %**, whatever the speed slider says.
- **Watchdog:** the phone sends a "still here" message several times a second while a drive button is held. If the Pi
  hears nothing for ~0.5 s, or the WebSocket closes, the motors stop.
- Motors stop on program exit, crash, Ctrl+C or SIGTERM (try/finally + signal handlers).
- Servos move in small steps, never all three at full speed at the same time.
- The soil sensor is never left powered.
- Only one phone may drive at a time; a second connection may watch but not drive (keeps it simple and safe).

### Files on the Pi

Follow the layout in `CLAUDE.md` (`config.py`, `motors.py`, `servos.py`, `soil.py`, `tests/`, `main.py`, systemd
service), and add:

- `camera.py` – one small class for streaming and stills.
- `web/` – the server and the single phone page (HTML/CSS/JS, no build step, no frameworks needed).
- `requirements.txt` and a step-by-step `README.md`: OS settings (I2C and camera), apt packages, the venv with
  `--system-site-packages`, starting it by hand, enabling the systemd service, and how to find the Pi's address from my
  phone.

---

## Part B – Leaf analysis program (computer)

A separate program in its own folder (`desktop/`) that runs on my laptop (Windows; keep it cross-platform). It uses Python.

### Getting photos into it (both ways)

1. **Import files** – I pick photos from my computer (ones I downloaded from the phone page or the zip). Drag-and-drop
   or a file/folder picker.
2. **Fetch from rover** – I type the rover address and press a button; the program downloads any photos (and their
   `.json` files) it does not already have, using the Pi's `/api/photos` API. This is manual – it only happens when I
   press the button.

Photos are copied into a local `library/` folder so the program keeps working when the rover is off.

### Analysis (keep it simple for now)

Use classic image processing with OpenCV – **no neural network yet**:

1. **Find the leaf:** convert to HSV, separate the leaf from the background (for example colour thresholds + the largest
   contour, or GrabCut). Show the mask so I can see whether it worked.
2. **Measure colour inside the leaf:** percentage of healthy green, yellow (chlorosis), and brown/black (dead tissue or
   lesions). Optionally count separate brown spots.
3. **Health score 0–100** from those percentages, and a label: **Healthy / Mild stress / Unhealthy**. Put every
   threshold and weight in one `analysis_config.py` file with comments, so I can tune them.
4. Be honest in the interface: this is a simple colour-based estimate, not a disease diagnosis. Bad lighting, shadows and
   a green background will confuse it – say that in the README with tips (fill the frame with one leaf, even light,
   plain background if possible).

Write the analysis as plain functions in its own module (`leaf_health.py`), separate from the interface, so a trained
model (for example one trained on the PlantVillage dataset) can be swapped in later.

### Interface

A simple desktop window (Tkinter, or a local web page – choose the simpler one and say why):

- List of photos in the library with thumbnails.
- **Analyse** button (selected photo) and **Analyse all** button – manual, nothing runs on its own.
- Result view: original photo, the leaf mask / colour overlay, the percentages, the score, the label, and the photo's
  saved info (time, soil reading).
- **Export results** to a CSV file (file name, time, soil %, green %, yellow %, brown %, score, label).

### Files on the computer

- `desktop/app.py`, `desktop/leaf_health.py`, `desktop/analysis_config.py`, `desktop/rover_client.py`
- `desktop/requirements.txt` and `desktop/README.md` (how to install and run on Windows).
- `desktop/tests/` with a tiny script that analyses a sample image and prints the result.

---

## How to work

1. Read `CLAUDE.md`. List anything in this prompt that conflicts with it or that you think is unclear, and ask me before
   writing code.
2. Show me a short plan (files and what each does), then build it in this order, so I can test each step on the real
   robot before the next one:
   1. Pi: `config.py` + hardware classes + `tests/` scripts (motors, servos, soil, i2c, camera).
   2. Pi: web server with live view, drive, STOP and watchdog.
   3. Pi: pan/tilt, lift, soil button, take photo, gallery, photo API.
   4. Pi: systemd service.
   5. Computer: import + library + analysis + results view + CSV export.
   6. Computer: "fetch from rover".
3. After each step, tell me exactly what to run and what I should see. I test on the real hardware; you cannot.
4. Never tell me to plug USB power into the Pi while the battery is connected.
