"""
Soil moisture sensor: resistive probe + LM393 module, analog output read by an ADS1115.

The probe corrodes if it is powered all the time, so its VCC comes from GPIO21 and
we only switch it on for the ~0.1 s it takes to read it.

We talk to the ADS1115 with plain smbus2 (a few register writes) instead of the
Adafruit library, which would need the whole Blinka layer installed.
"""

import random
import threading
import time

import config

# ADS1115 registers
_REG_CONVERSION = 0x00
_REG_CONFIG = 0x01

# Config register for ONE single-shot conversion:
#   bit 15     OS   = 1    start a conversion
#   bits 14-12 MUX  = 1xx  input AINx against GND (the xx is the channel, added below)
#   bits 11-9  PGA  = 001  gain 1, range +/-4.096 V (the sensor gives 0-3.3 V)
#   bit 8      MODE = 1    single-shot (convert once, then sleep)
#   bits 7-5   DR   = 100  128 samples per second
#   bits 4-0   comparator disabled (0b00011)
_CONFIG_BASE = 0b1_100_001_1_100_00011
_VOLTS_PER_BIT = 4.096 / 32768.0


def volts_to_percent(volts):
    """Map a voltage to 0 % (dry) .. 100 % (wet) using the calibration in config.py."""
    span = config.SOIL_DRY_V - config.SOIL_WET_V
    if span == 0:
        return 0.0
    percent = (config.SOIL_DRY_V - volts) / span * 100.0
    return max(0.0, min(100.0, percent))


class SoilSensor:
    def __init__(self, fake=False):
        # fake=True lets you run the web server on a laptop with no hardware.
        self.fake = fake
        self._lock = threading.Lock()  # only one reading at a time
        self.last_reading = None       # dict, see read()
        if fake:
            return
        from gpiozero import DigitalOutputDevice
        from smbus2 import SMBus
        self.power = DigitalOutputDevice(config.SOIL_POWER_PIN, initial_value=False)
        self.bus = SMBus(config.I2C_BUS)

    def _read_adc_volts(self):
        config_word = _CONFIG_BASE | (config.SOIL_ADC_CHANNEL << 12)
        # The ADS1115 wants the high byte first.
        self.bus.write_i2c_block_data(config.ADS1115_ADDRESS, _REG_CONFIG,
                                      [(config_word >> 8) & 0xFF, config_word & 0xFF])
        time.sleep(0.01)  # one conversion at 128 SPS takes ~8 ms
        high, low = self.bus.read_i2c_block_data(config.ADS1115_ADDRESS, _REG_CONVERSION, 2)
        raw = (high << 8) | low
        if raw >= 0x8000:  # the result is a signed 16-bit number
            raw -= 0x10000
        return raw * _VOLTS_PER_BIT

    def read(self):
        """Power the probe, average several samples, power it off.
        Returns {"volts": float, "percent": float, "time": unix_time}."""
        with self._lock:
            if self.fake:
                volts = random.uniform(config.SOIL_WET_V, config.SOIL_DRY_V)
            else:
                try:
                    self.power.on()
                    time.sleep(config.SOIL_WARMUP_S)
                    samples = [self._read_adc_volts() for _ in range(config.SOIL_SAMPLES)]
                finally:
                    # Always switch the probe off again, even if the I2C read failed.
                    self.power.off()
                volts = sum(samples) / len(samples)

            self.last_reading = {
                "volts": round(volts, 3),
                "percent": round(volts_to_percent(volts), 1),
                "time": time.time(),
            }
            return self.last_reading

    def recent_reading(self):
        """The last reading if it is fresh enough to attach to a photo, else None."""
        reading = self.last_reading
        if reading and time.time() - reading["time"] <= config.SOIL_READING_MAX_AGE_S:
            return reading
        return None

    def close(self):
        if self.fake:
            return
        self.power.off()
        self.power.close()
        self.bus.close()
