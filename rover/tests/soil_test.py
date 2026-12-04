"""
Soil sensor test: prints voltage and moisture % once a second. Ctrl+C to stop.

Run from the rover folder:   python tests/soil_test.py

Calibrate:
  1. Probe in the air        -> note the volts, put it in config.py as SOIL_DRY_V
  2. Probe in a glass of water -> note the volts, put it in config.py as SOIL_WET_V
The probe is only powered for ~0.1 s per reading, so leaving this running is safe.
"""

import time

import _path  # noqa: F401
from soil import SoilSensor

sensor = SoilSensor()
try:
    while True:
        reading = sensor.read()
        print(f"{reading['volts']:.3f} V   {reading['percent']:5.1f} %")
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    sensor.close()  # makes sure GPIO21 is LOW (probe off)
    print("Sensor off.")
