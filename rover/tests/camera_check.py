"""
Camera check: takes one full-resolution photo and prints its size.

Run from the rover folder:   python tests/camera_check.py
Stop main.py / the tarlai service first - only one program can use the camera.

If it fails, first check the camera is detected at all:
    rpicam-hello --list-cameras
It should list "imx219". If not, re-seat the ribbon cable (contacts facing the
board on the Pi Zero) and reboot.
"""

import os
import sys

import _path  # noqa: F401
from camera import Camera

PATH = os.path.expanduser("~/camera_check.jpg")

camera = Camera()
if not camera.available:
    print("Camera not available:", camera.error)
    sys.exit(1)
try:
    camera.take_photo(PATH)
finally:
    camera.close()

try:
    from PIL import Image
    with Image.open(PATH) as image:
        print(f"Saved {PATH}: {image.size[0]} x {image.size[1]} pixels, "
              f"{os.path.getsize(PATH) // 1024} KB")
except ImportError:
    print(f"Saved {PATH}: {os.path.getsize(PATH) // 1024} KB")
