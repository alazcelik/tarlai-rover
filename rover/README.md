# tarlAI rover (Raspberry Pi program)

Web control for the rover. Open a page on your phone (same Wi-Fi) to drive, move the camera head and
lift, read the soil sensor and take photos. Everything is manual.

> **No login.** Anyone on the same Wi-Fi network can open the page and drive the rover. Fine for your
> own network while testing; do not run it on a public or shared network.

> **Power:** the Pi is powered from the battery through its 5 V pins. Never plug USB power into the Pi
> while the battery is switched on.

## Files

| File | What it does |
|---|---|
| `config.py` | Every pin number, the 70 % motor cap, servo and soil calibration. Edit settings here. |
| `motors.py` | Left/right tracks (TB6612FNG). |
| `servos.py` | Pan, tilt, lift. Moves servos in small steps. pigpio, or gpiozero as fallback. |
| `soil.py` | Soil sensor via ADS1115; powers the probe only while reading. |
| `camera.py` | Live view stream + full-resolution photos (Camera V2.1). |
| `controller.py` | `RoverController`: the one object the web server calls. Watchdog lives here. |
| `main.py` | Web server (Flask + WebSocket). Start the program with this. |
| `web/` | The phone page. |
| `tests/` | One small script per part. |
| `tarlai.service` | Starts `main.py` at boot. |

## 1. Prepare the Pi (once)

On Raspberry Pi OS Lite (Bookworm or newer):

```bash
sudo raspi-config
```

- *Interface Options → I2C → Yes*
- *System Options → Hostname →* `tarlai` (then the page is at `http://tarlai.local:8000`)
- The camera is detected automatically on current Raspberry Pi OS; there is no camera setting to switch on.

Reboot, then install packages:

```bash
sudo apt update && sudo apt install -y python3-gpiozero python3-lgpio python3-picamera2 python3-flask python3-pil python3-venv i2c-tools
```

Optional, for jitter-free servos (if apt says the package doesn't exist, skip it; the code falls back
to gpiozero by itself):

```bash
sudo apt install -y pigpio python3-pigpio && sudo systemctl enable --now pigpiod
```

## 2. Copy the code and make the venv

Copy this `rover` folder to the Pi as `~/tarlai/rover` (for example with WinSCP, or from the
PC: `scp -r rover <user>@tarlai.local:~/tarlai/`). Then on the Pi:

```bash
python3 -m venv --system-site-packages ~/tarlai/venv
```

```bash
~/tarlai/venv/bin/pip install -r ~/tarlai/rover/requirements.txt
```

`--system-site-packages` lets the venv use the GPIO and camera packages installed with apt.

## 3. Test each part (in this order)

Run these from the `~/tarlai/rover` folder with the venv's Python. **Put the rover on a box so the
tracks are off the ground.**

```bash
cd ~/tarlai/rover
```

| Command | What you should see |
|---|---|
| `i2cdetect -y 1` | `48` in the table |
| `~/tarlai/venv/bin/python tests/i2c_check.py` | `OK: ADS1115 found at 0x48` |
| `~/tarlai/venv/bin/python tests/motor_left.py` | Left track: forward 1 s, then reverse 1 s. Wrong way first → `INVERT_LEFT = True` |
| `~/tarlai/venv/bin/python tests/motor_right.py` | Right track the same. Wrong way first → `INVERT_RIGHT = True` |
| `~/tarlai/venv/bin/python tests/servo_test.py pan` | Pan: centre, slowly to min, max, centre. Also `tilt`, `lift` |
| `~/tarlai/venv/bin/python tests/soil_test.py` | Volts and % every second. Calibrate `SOIL_DRY_V` (in air) / `SOIL_WET_V` (in water) |
| `rpicam-hello --list-cameras` | Lists `imx219` |
| `~/tarlai/venv/bin/python tests/camera_check.py` | `Saved ... 3280 x 2464 pixels` |

**Servo calibration:** limits start at the safe 1000–2000 µs. If a servo can turn further without
hitting anything, widen `PAN_MIN_US`/`PAN_MAX_US` etc. in `config.py` in small steps (50 µs) and
re-run the test. If it buzzes or hits the frame, narrow them. Set `LIFT_UP_US` / `LIFT_DOWN_US` to
the two positions you want.

## 4. Run it

```bash
~/tarlai/venv/bin/python main.py
```

On your phone (same Wi-Fi) open `http://tarlai.local:8000`. If `.local` names don't work on your
phone, use the Pi's IP address instead. Find it with:

```bash
hostname -I
```

and open `http://<that address>:8000`. Ctrl+C stops the program (and the motors).

### The phone page

- **Live view** at the top, with **Take photo** (full resolution; the live view pauses about a second).
- **Drive:** hold ▲ ▼ to go forward/back, ⟲ ⟳ to spin on the spot. Let go = stop. Speed slider sets
  the top speed (100 % on the slider is still only 70 % motor duty).
- **STOP** (red, always at the bottom) works from any phone.
- **Camera head** sliders, **Centre** button. **Lift** UP / DOWN.
- **Read soil:** one reading. Photos taken within 5 minutes of a reading remember it.
- **Photos:** gallery with Download / Delete and **Download all (.zip)**.

### Safety built in

- Motor duty never goes over 70 %.
- **Watchdog:** the phone repeats the drive command every 0.1 s while a button is held. If the Pi hears
  nothing for 0.5 s (finger lifted, Wi-Fi lost, phone locked), the motors stop.
- If the driving phone disconnects, the motors stop at once.
- Only one phone can drive at a time; others can watch, take photos and press STOP.
- Ctrl+C, `systemctl stop`, or a crash: motors stop, servos are released, soil probe is switched off.

## 5. Start at boot (systemd)

This installs the service with your username filled in:

```bash
sed "s/USERNAME/$USER/g" ~/tarlai/rover/tarlai.service | sudo tee /etc/systemd/system/tarlai.service
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now tarlai
```

Useful commands:

```bash
sudo systemctl status tarlai
```

```bash
journalctl -u tarlai -f
```

```bash
sudo systemctl stop tarlai
```

Stop the service before running any `tests/` script; only one program can use the camera and pins.

## Test the page on a laptop (no robot)

`python main.py --fake` runs with pretend GPIO pins and a pretend soil sensor (no camera). Needs
`pip install flask flask-sock gpiozero`. Photos go to `~/tarlai/photos` on that computer.

## Photos

Saved in `~/tarlai/photos/` as `YYYY-MM-DD_HH-MM-SS.jpg`, each with a `.json` file (time, servo
positions, soil reading) and a thumbnail in `thumbs/`. The computer program gets them through:

- `GET /api/photos`: the list, as JSON
- `GET /api/photos/<name>`: one photo
- `GET /api/photos.zip`: all of them

## Later: WebRTC instead of the web page link

All hardware actions go through `RoverController` (`drive`, `stop`, `set_servo`, `set_lift`, ...).
The WebSocket handler in `main.py` only turns JSON messages into those calls (`handle_message`).
A WebRTC version (for example with `aiortc`) would send the **same JSON messages** over a data channel
and call `handle_message` too, and send the camera as a WebRTC video track instead of MJPEG. The motor,
servo, soil and camera code would not change.
