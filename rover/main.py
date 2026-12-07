"""
tarlAI rover - main program.

Starts a small web server. Open http://<pi-name>.local:8000 on a phone that is on the
same Wi-Fi to drive the rover, move the camera, read the soil and take photos.

Run by hand:     python main.py
Laptop testing:  python main.py --fake      (no GPIO, no I2C, no camera needed)

SECURITY NOTE: there is no login. Anyone on the same Wi-Fi can open the page and
drive the rover. That is OK for testing on your own network, not on a public one.

Why Flask: it is the most widely documented Python web framework, it is in the
Raspberry Pi OS apt repository, and with the small flask-sock add-on it can do
WebSockets, which we need for responsive driving. Flask's built-in server is not
meant for big websites, but for one or two phones talking to one robot it is fine.
"""

import argparse
import itertools
import json
import os
import re
import signal
import sys
import tempfile
import time
import zipfile

from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory
from flask_sock import Sock

import config

# Photo names look like 2026-11-17_14-32-05.jpg (maybe with _2). Anything else is
# refused, so nobody can ask for "../../etc/passwd".
PHOTO_NAME = re.compile(r"^[0-9A-Za-z_\-]+\.(jpg|json)$")

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")

app = Flask(__name__, static_folder=None)
sock = Sock(app)


@app.after_request
def _allow_the_app(response):
    # The tarlAI phone app and Studio are not served by this rover, so the browser inside
    # them would block their requests (photos, soil readings) without this header.
    # Only devices on the rover's own Wi-Fi can reach this server anyway.
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response
rover = None                 # created in main()
_client_ids = itertools.count(1)


def _check_name(name):
    if not PHOTO_NAME.match(name):
        abort(400, "bad photo name")
    return name


# ---------------------------------------------------------------------- pages


@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(WEB_DIR, filename)


@app.route("/stream.mjpg")
def stream():
    """Live view: an endless multipart response, one JPEG per part.
    Browsers show this directly in an <img> tag."""
    if not rover.camera.available:
        abort(503, rover.camera.error or "camera not available")

    def generate():
        for frame in rover.camera.frames():
            yield (b"--frame\r\nContent-Type: image/jpeg\r\n"
                   b"Content-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


# ---------------------------------------------------------------------- control link


@sock.route("/ws")
def control_socket(ws):
    """One WebSocket per phone. Messages are small JSON objects, for example:
        {"type": "drive", "throttle": 1, "turn": 0, "speed": 0.6}
        {"type": "stop"}
        {"type": "servo", "name": "pan", "us": 1600}
        {"type": "center"}
        {"type": "lift", "position": "up"}
        {"type": "ping"}
    The server answers with {"type": "status", ...} about twice a second.

    A future WebRTC version would receive the same messages on a data channel and
    pass them to handle_message() unchanged."""
    client_id = next(_client_ids)
    print(f"[web] phone {client_id} connected")
    last_status = 0.0
    try:
        while True:
            # Wait up to 0.1 s for a message, then loop round to send status.
            text = ws.receive(timeout=0.1)
            if text is not None:
                reply = handle_message(client_id, text)
                if reply:
                    ws.send(json.dumps(reply))
            if time.monotonic() - last_status > 0.5:
                ws.send(json.dumps(rover.status(client_id)))
                last_status = time.monotonic()
    except Exception as error:  # the phone closed the page, Wi-Fi dropped, ...
        print(f"[web] phone {client_id} disconnected ({error.__class__.__name__})")
    finally:
        # If this phone was driving, the rover stops right now (no waiting for the watchdog).
        rover.release_driver(client_id)


def handle_message(client_id, text):
    try:
        message = json.loads(text)
        kind = message.get("type")
        if kind == "drive":
            ok = rover.drive(client_id, message.get("throttle", 0), message.get("turn", 0),
                             message.get("speed", config.DEFAULT_SPEED))
            if not ok:
                return {"type": "error", "message": "Another phone is driving."}
        elif kind == "stop":
            rover.stop()
        elif kind == "servo":
            rover.set_servo(message["name"], int(message["us"]))
        elif kind == "center":
            rover.center_head()
        elif kind == "lift":
            rover.set_lift(message["position"])
        elif kind == "ping":
            pass
        else:
            return {"type": "error", "message": f"unknown message type {kind!r}"}
    except Exception as error:
        return {"type": "error", "message": str(error)}
    return None


# ---------------------------------------------------------------------- HTTP API
# Used by the phone page (take photo, soil, gallery) and by the computer program.


@app.route("/api/config")
def api_config():
    """Settings the phone page needs to draw its sliders with the right limits."""
    return jsonify({
        "default_speed": config.DEFAULT_SPEED,
        "pan": {"min": config.PAN_MIN_US, "max": config.PAN_MAX_US, "center": config.PAN_CENTER_US},
        "tilt": {"min": config.TILT_MIN_US, "max": config.TILT_MAX_US, "center": config.TILT_CENTER_US},
    })


@app.route("/api/soil", methods=["POST"])
def api_soil():
    try:
        return jsonify(rover.read_soil())
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@app.route("/api/photo", methods=["POST"])
def api_take_photo():
    try:
        return jsonify(rover.take_photo())
    except Exception as error:
        return jsonify({"error": str(error)}), 500


@app.route("/api/photos")
def api_list_photos():
    return jsonify(rover.list_photos())


@app.route("/api/photos/<name>")
def api_get_photo(name):
    _check_name(name)
    folder = rover.thumb_dir if request.args.get("thumb") else rover.photo_dir
    download = bool(request.args.get("download"))
    return send_from_directory(folder, name, as_attachment=download)


@app.route("/api/photos/<name>", methods=["DELETE"])
def api_delete_photo(name):
    _check_name(name)
    rover.delete_photo(name)
    return jsonify({"deleted": name})


@app.route("/api/photos.zip")
def api_zip_photos():
    # Build the zip in a temporary FILE, not in memory: 100 full-size photos are
    # several hundred MB and the Pi Zero only has 512 MB of RAM.
    # ZIP_STORED = no compression; JPEGs are already compressed, so it would only waste CPU.
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp.close()
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_STORED) as archive:
        for path in sorted(rover.photo_dir.iterdir()):
            if path.is_file() and path.suffix in (".jpg", ".json"):
                archive.write(path, path.name)
    response = send_file(tmp.name, as_attachment=True,
                         download_name=time.strftime("tarlai-photos_%Y-%m-%d_%H-%M.zip"))
    # Delete the temporary file once the download has been sent.
    response.call_on_close(lambda: _remove_quietly(tmp.name))
    return response


def _remove_quietly(path):
    try:
        os.remove(path)
    except OSError:
        pass


# ---------------------------------------------------------------------- start / stop


def _on_signal(signum, frame):
    # systemd stops the service with SIGTERM. Turning it into SystemExit makes
    # Python run the `finally:` block below, which stops the motors.
    raise SystemExit(0)


def main():
    global rover
    parser = argparse.ArgumentParser(description="tarlAI rover web control")
    parser.add_argument("--fake", action="store_true",
                        help="run without real hardware (for testing the web page on a laptop)")
    args = parser.parse_args()

    if args.fake:
        # gpiozero's mock pins pretend to be GPIO pins, so the motor/servo code runs anywhere.
        from gpiozero import Device
        from gpiozero.pins.mock import MockFactory, MockPWMPin
        Device.pin_factory = MockFactory(pin_class=MockPWMPin)
        print("[main] FAKE hardware mode")

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)

    # Import here (not at the top) so the --fake pin factory is set up first.
    from controller import RoverController
    rover = RoverController(fake=args.fake)
    try:
        print(f"[main] open http://<this-pi>.local:{config.WEB_PORT} on your phone")
        # threaded=True: the live stream, the WebSocket and photo downloads each
        # get their own thread, so one does not block the others.
        app.run(host=config.WEB_HOST, port=config.WEB_PORT, threaded=True, debug=False)
    finally:
        print("[main] stopping motors and releasing hardware")
        rover.close()


if __name__ == "__main__":
    sys.exit(main())
