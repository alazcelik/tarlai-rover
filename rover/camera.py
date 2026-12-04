"""
Raspberry Pi Camera Module V2.1 (IMX219) using picamera2.

One camera object does two jobs:
  * a small MJPEG live stream (640x480) for the phone page
  * full-resolution photos (3280x2464) when you press "Take photo"

Why we stop the stream to take a photo: a full-resolution still configuration
needs big memory buffers. Running it ALL the time on a Pi Zero 2 W (512 MB RAM)
would be slow and could run out of camera memory. So the stream runs in a small
video mode, and for a photo we briefly switch to still mode and back. The live
view freezes for about a second while that happens.

If picamera2 is not installed (for example when testing on a laptop), the
camera is simply marked as unavailable and everything else keeps working.
"""

import io
import threading
import time

import config


class _StreamBuffer(io.BufferedIOBase):
    """picamera2's encoder writes each finished JPEG frame here; web clients wait for it."""

    def __init__(self):
        self.frame = None
        self.condition = threading.Condition()

    def write(self, data):
        with self.condition:
            self.frame = data
            self.condition.notify_all()
        return len(data)


class Camera:
    def __init__(self):
        self.available = False
        self.error = None
        self.stream = _StreamBuffer()
        self._lock = threading.Lock()  # one photo at a time
        try:
            from picamera2 import Picamera2
            from picamera2.encoders import MJPEGEncoder
            from picamera2.outputs import FileOutput
        except ImportError as error:
            self.error = f"picamera2 not installed ({error})"
            print(f"[camera] {self.error}")
            return

        self._MJPEGEncoder = MJPEGEncoder
        self._FileOutput = FileOutput
        try:
            self.picam2 = Picamera2()
            self.video_config = self.picam2.create_video_configuration(
                main={"size": config.STREAM_SIZE},
                controls={"FrameRate": config.STREAM_FPS})
            self.still_config = self.picam2.create_still_configuration(
                main={"size": config.PHOTO_SIZE})
            self._start_stream()
            self.available = True
        except Exception as error:  # e.g. ribbon cable not seated, camera not detected
            self.error = f"camera failed to start ({error})"
            print(f"[camera] {self.error}")

    def _start_stream(self):
        self.picam2.configure(self.video_config)
        # MJPEGEncoder uses the Pi's hardware encoder, so streaming costs little CPU.
        self.picam2.start_recording(self._MJPEGEncoder(), self._FileOutput(self.stream))

    def frames(self):
        """Generator of JPEG frames for the live view. Waits for each new frame."""
        while True:
            with self.stream.condition:
                # Timeout so a stopped stream (during a photo) does not hang forever.
                self.stream.condition.wait(timeout=2.0)
                frame = self.stream.frame
            if frame is not None:
                yield frame

    def take_photo(self, path):
        """Save one full-resolution JPEG to `path`."""
        if not self.available:
            raise RuntimeError(self.error or "camera not available")
        with self._lock:
            self.picam2.stop_recording()
            try:
                self.picam2.configure(self.still_config)
                self.picam2.start()
                # Give auto-exposure and white balance a moment to adjust to full-res mode.
                time.sleep(config.PHOTO_SETTLE_S)
                self.picam2.capture_file(str(path))
            finally:
                # Whatever happened, get the live view running again.
                # (stop() does nothing if the camera is already stopped.)
                self.picam2.stop()
                self._start_stream()

    def close(self):
        if self.available:
            try:
                self.picam2.stop_recording()
            except Exception:
                pass
            self.picam2.close()
