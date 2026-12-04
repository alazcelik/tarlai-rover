"""
I2C check: confirms the ADS1115 answers at address 0x48 on I2C bus 1.

Run from the rover folder:   python tests/i2c_check.py
(Same idea as `i2cdetect -y 1`, which should show 48.)
"""

import sys

import _path  # noqa: F401
import config
from smbus2 import SMBus

try:
    with SMBus(config.I2C_BUS) as bus:
        # Read the 2-byte config register. After power-up it is 0x8583.
        high, low = bus.read_i2c_block_data(config.ADS1115_ADDRESS, 0x01, 2)
except FileNotFoundError:
    print("No /dev/i2c-1. Enable I2C: sudo raspi-config -> Interface Options -> I2C, then reboot.")
    sys.exit(1)
except OSError as error:
    print(f"Nothing answered at 0x{config.ADS1115_ADDRESS:02X} ({error}).")
    print("Check SDA/SCL/VDD/GND wiring to the ADS1115 and that ADDR is tied to GND.")
    sys.exit(1)

print(f"OK: ADS1115 found at 0x{config.ADS1115_ADDRESS:02X} (config register 0x{high:02X}{low:02X})")
