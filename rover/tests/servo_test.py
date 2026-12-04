"""
Servo test: each servo goes to its centre, then slowly to its min and max limits.

Run from the rover folder:
    python tests/servo_test.py          (all three, one after another)
    python tests/servo_test.py pan      (only one: pan, tilt or lift)

Use this to CALIBRATE: watch each movement. If the head hits its own frame or the
servo buzzes at a limit, that limit is too far - change it in config.py.
Lift only moves between LIFT_UP_US and LIFT_DOWN_US.
"""

import sys
import time

import _path  # noqa: F401
import config
from servos import Servos


def move_slowly(servos, name, us):
    """Set a target, then keep stepping until the servo gets there."""
    print(f"  {name} -> {us} us")
    servos.set_target(name, us)
    while servos.positions()[name] != servos.targets()[name]:
        servos.step()
        time.sleep(0.02)
    time.sleep(0.5)


LIMITS = {
    "pan": (config.PAN_CENTER_US, config.PAN_MIN_US, config.PAN_MAX_US),
    "tilt": (config.TILT_CENTER_US, config.TILT_MIN_US, config.TILT_MAX_US),
    "lift": (config.LIFT_UP_US, config.LIFT_DOWN_US, config.LIFT_UP_US),
}

names = sys.argv[1:] or ["pan", "tilt", "lift"]
servos = Servos()
try:
    for name in names:
        center, low, high = LIMITS[name]
        print(f"{name.upper()} (GPIO {servos.servos[name].pin})")
        move_slowly(servos, name, center)
        move_slowly(servos, name, low)
        move_slowly(servos, name, high)
        move_slowly(servos, name, center)
finally:
    servos.close()
    print("Servos released.")
