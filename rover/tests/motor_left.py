"""
Left motor test: 30 % duty forward for 1 s, pause, 30 % reverse for 1 s.

PUT THE ROVER ON A BOX so the tracks are off the ground before running this.
Run from the rover folder:   python tests/motor_left.py

What you should see: the LEFT track turns forward, stops, then turns backward.
If it turns backward first, set INVERT_LEFT = True in config.py.
If the RIGHT track moves instead, the left/right motor wires are swapped.
"""

import time

import _path  # noqa: F401  (makes the imports below work)
from motors import Tracks

DUTY = 0.30  # 30 % - well below the 70 % cap

tracks = Tracks()
try:
    print("Left track FORWARD at 30 % ...")
    tracks.set_left_duty(DUTY)
    time.sleep(1)
    tracks.stop()
    time.sleep(0.5)

    print("Left track REVERSE at 30 % ...")
    tracks.set_left_duty(-DUTY)
    time.sleep(1)
finally:
    # Runs even if you press Ctrl+C or something goes wrong.
    tracks.close()
    print("Stopped.")
