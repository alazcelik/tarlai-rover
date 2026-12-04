"""
RoverController: the one object the web server talks to.

It knows nothing about the web. The web page sends messages over a WebSocket and
the server turns them into calls like drive(), set_servo() or take_photo().
That separation is on purpose: later a WebRTC data channel can replace the WebSocket
and call these SAME methods, without touching the hardware code.

It also runs the background "control loop" (every 20 ms) that:
  * stops the motors if drive commands stop arriving (watchdog)
  * moves the servos a small step towards their targets
"""

import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

import config
from camera import Camera
from motors import Tracks
from servos import Servos
from soil import SoilSensor

LOOP_PERIOD_S = 0.02  # 20 ms = one servo frame


class RoverController:
    def __init__(self, fake=False):
        self.photo_dir = Path(os.path.expanduser(config.PHOTO_DIR))
        self.thumb_dir = self.photo_dir / "thumbs"
        self.thumb_dir.mkdir(parents=True, exist_ok=True)

        self.tracks = Tracks()
        self.servos = Servos(use_pigpio=config.USE_PIGPIO and not fake)
        self.soil = SoilSensor(fake=fake)
        self.camera = Camera()

        self.speed = config.DEFAULT_SPEED
        self.last_drive_time = 0.0
        # Only one phone may drive at a time. This holds that phone's id (or None).
        self.driver_id = None
        self._drive_lock = threading.Lock()

        self._running = True
        self._loop_thread = threading.Thread(target=self._control_loop, daemon=True)
        self._loop_thread.start()

    # ------------------------------------------------------------------ driving

    def claim_driver(self, client_id):
        """Returns True if this client is (now) the driver."""
        with self._drive_lock:
            if self.driver_id is None:
                self.driver_id = client_id
            return self.driver_id == client_id

    def release_driver(self, client_id):
        """Called when a phone disconnects. If it was driving, stop the rover."""
        with self._drive_lock:
            if self.driver_id == client_id:
                self.driver_id = None
                self.tracks.stop()

    def drive(self, client_id, throttle, turn, speed):
        """throttle: -1 back .. +1 forward. turn: -1 spin left .. +1 spin right.
        speed: 0..1, the slider on the phone. Must be repeated every <0.5 s to keep moving."""
        if not self.claim_driver(client_id):
            return False  # another phone is driving; ignore
        self.speed = max(0.0, min(1.0, float(speed)))
        throttle = max(-1.0, min(1.0, float(throttle)))
        turn = max(-1.0, min(1.0, float(turn))) * config.TURN_SPEED_FACTOR
        # Tank mixing: to turn right, the left track goes faster than the right one.
        left = (throttle + turn) * self.speed
        right = (throttle - turn) * self.speed
        with self._drive_lock:
            self.last_drive_time = time.monotonic()
            self.tracks.set(left, right)
        return True

    def stop(self):
        """The big red STOP button. Works from ANY phone, driver or not."""
        with self._drive_lock:
            self.tracks.stop()

    # ------------------------------------------------------------------ servos

    def set_servo(self, name, us):
        if name not in ("pan", "tilt"):
            raise ValueError("only pan and tilt take a free position; use set_lift for lift")
        self.servos.set_target(name, us)

    def center_head(self):
        self.servos.center()

    def set_lift(self, position):
        self.servos.set_lift(position)

    # ------------------------------------------------------------------ soil

    def read_soil(self):
        return self.soil.read()

    # ------------------------------------------------------------------ photos

    def take_photo(self):
        """Take a full-res photo, save it with a .json info file and a thumbnail.
        Returns the photo's info dict."""
        # Stop driving while the camera switches mode: the live view freezes for
        # about a second, and you should not be driving blind.
        self.stop()
        name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        # Two photos in the same second would get the same name; add a counter.
        counter = 1
        base = name
        while (self.photo_dir / f"{name}.jpg").exists():
            counter += 1
            name = f"{base}_{counter}"
        photo_path = self.photo_dir / f"{name}.jpg"

        self.camera.take_photo(photo_path)

        info = {
            "name": f"{name}.jpg",
            "taken_at": datetime.now().isoformat(timespec="seconds"),
            "servos_us": self.servos.positions(),
            "lift": self.servos.lift_position,
            "soil": self.soil.recent_reading(),  # None if no recent reading
        }
        with open(self.photo_dir / f"{name}.json", "w") as f:
            json.dump(info, f, indent=2)
        self._make_thumbnail(photo_path)
        return info

    def _make_thumbnail(self, photo_path):
        # Small copies make the phone's gallery fast. Pillow comes with picamera2;
        # if it is missing the gallery just shows the full photo instead.
        try:
            from PIL import Image
            with Image.open(photo_path) as image:
                image.thumbnail(config.THUMB_SIZE)
                image.save(self.thumb_dir / photo_path.name, quality=80)
        except Exception as error:
            print(f"[photo] no thumbnail for {photo_path.name}: {error}")

    def list_photos(self):
        """Newest first. Each item: name, size in bytes, info from its .json file."""
        photos = []
        for path in sorted(self.photo_dir.glob("*.jpg"), reverse=True):
            info = None
            json_path = path.with_suffix(".json")
            if json_path.exists():
                try:
                    with open(json_path) as f:
                        info = json.load(f)
                except ValueError:
                    pass
            photos.append({
                "name": path.name,
                "size": path.stat().st_size,
                "has_thumb": (self.thumb_dir / path.name).exists(),
                "info": info,
            })
        return photos

    def delete_photo(self, name):
        stem = Path(name).stem
        for path in (self.photo_dir / f"{stem}.jpg", self.photo_dir / f"{stem}.json",
                     self.thumb_dir / f"{stem}.jpg"):
            if path.exists():
                path.unlink()

    # ------------------------------------------------------------------ status

    def status(self, client_id):
        return {
            "type": "status",
            "is_driver": self.driver_id == client_id,
            "someone_else_driving": self.driver_id not in (None, client_id),
            "left": round(self.tracks.left_speed, 2),
            "right": round(self.tracks.right_speed, 2),
            "speed": self.speed,
            "servos": self.servos.targets(),
            "lift": self.servos.lift_position,
            "soil": self.soil.last_reading,
            "camera": self.camera.available,
            "camera_error": self.camera.error,
        }

    # ------------------------------------------------------------------ background loop

    def _control_loop(self):
        while self._running:
            # Watchdog: if the phone stopped sending drive commands (released the
            # button, lost Wi-Fi, browser crashed...), stop the motors.
            with self._drive_lock:
                quiet_for = time.monotonic() - self.last_drive_time
                if self.tracks.moving and quiet_for > config.DRIVE_WATCHDOG_S:
                    self.tracks.stop()
            self.servos.step()
            time.sleep(LOOP_PERIOD_S)

    def close(self):
        """Make everything safe. Called on exit, Ctrl+C, SIGTERM or a crash."""
        self._running = False
        # Wait for the control loop to finish its last pass, so it does not touch
        # the servos after we have closed them.
        self._loop_thread.join(timeout=1.0)
        # Motors first - they are the thing that can drive off a table.
        try:
            self.tracks.close()
        except Exception as error:
            print(f"[close] motors: {error}")
        for part in (self.servos, self.soil, self.camera):
            try:
                part.close()
            except Exception as error:
                print(f"[close] {part.__class__.__name__}: {error}")
