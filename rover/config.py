"""
tarlAI rover - every setting in one place.

Rule for this project: pin numbers and calibration values live ONLY in this file.
Every other file imports them from here, so if a wire ever moves you change one line.

Pin numbers are BCM GPIO numbers (not physical header pin numbers).
They match the board that was actually soldered (see CLAUDE.md).
"""

# ---------------------------------------------------------------------------
# Track motors (TB6612FNG). STBY/PWMA/PWMB are wired to 3.3 V, so speed is
# set by PWM on the IN pins.
# ---------------------------------------------------------------------------
LEFT_MOTOR_IN1 = 23    # TB6612 AIN1, physical pin 16
LEFT_MOTOR_IN2 = 24    # TB6612 AIN2, physical pin 18
RIGHT_MOTOR_IN1 = 18   # TB6612 BIN1, physical pin 12
RIGHT_MOTOR_IN2 = 25   # TB6612 BIN2, physical pin 22

# The motors are 6 V motors but the battery can be 8.4 V when full.
# 0.70 * 8.4 V = 5.9 V, so we never give a motor more than 70 % duty.
MOTOR_MAX_DUTY = 0.70

# If a track drives backwards when you press "forward", set its INVERT to True
# instead of re-soldering the motor wires.
INVERT_LEFT = False
INVERT_RIGHT = False

# How fast the rover spins on the spot compared with driving straight.
# Spinning a tracked vehicle needs a lot of force, but too fast is hard to control.
TURN_SPEED_FACTOR = 0.8

# Speed slider value the phone page starts with (0.0 - 1.0 of the allowed maximum).
DEFAULT_SPEED = 0.6

# Safety watchdog: the phone sends "keep driving" messages several times a second.
# If nothing arrives for this many seconds, the motors stop on their own.
DRIVE_WATCHDOG_S = 0.5

# ---------------------------------------------------------------------------
# Servos (3 x MG90S). Pulse widths are in microseconds (us).
# NOT CALIBRATED YET: the limits below are the safe 1000-2000 us range from
# CLAUDE.md. Use tests/servo_test.py on the real robot, then widen them carefully.
# ---------------------------------------------------------------------------
PAN_PIN = 12    # physical pin 32
TILT_PIN = 20   # physical pin 38
LIFT_PIN = 16   # physical pin 36

PAN_MIN_US = 1000
PAN_CENTER_US = 1500
PAN_MAX_US = 2000

TILT_MIN_US = 1000
TILT_CENTER_US = 1500
TILT_MAX_US = 2000

# The lift servo only ever goes to one of these two positions.
LIFT_UP_US = 1200
LIFT_DOWN_US = 1800
LIFT_START = "up"   # where the lift goes when the program starts

# How far a servo may move every 20 ms. Small steps = smooth movement and no big
# current spikes on the servo 5 V supply. 15 us per 20 ms = 750 us per second.
SERVO_STEP_US = 15

# Try pigpio first (jitter-free pulses). If the pigpiod daemon is not running or
# not installed, the code falls back to gpiozero automatically.
USE_PIGPIO = True

# ---------------------------------------------------------------------------
# Soil sensor through the ADS1115 ADC
# ---------------------------------------------------------------------------
I2C_BUS = 1
ADS1115_ADDRESS = 0x48   # ADDR pin tied to GND
SOIL_ADC_CHANNEL = 0     # soil module AO -> ADS1115 A0
SOIL_POWER_PIN = 21      # physical pin 40, HIGH = sensor powered

SOIL_WARMUP_S = 0.1      # wait after powering the sensor before reading
SOIL_SAMPLES = 10        # readings averaged together to smooth out noise

# Calibrate these on the real sensor with tests/soil_test.py:
#   SOIL_DRY_V = reading with the probe in the air
#   SOIL_WET_V = reading with the probe in a glass of water
# Resistive probes usually read HIGHER when dry.
SOIL_DRY_V = 3.0
SOIL_WET_V = 1.2

# A photo remembers the latest soil reading only if it is fresher than this.
SOIL_READING_MAX_AGE_S = 300

# ---------------------------------------------------------------------------
# Camera (Raspberry Pi Camera Module V2.1, on the CSI ribbon connector)
# ---------------------------------------------------------------------------
STREAM_SIZE = (640, 480)   # live view on the phone; small so the Pi Zero keeps up
STREAM_FPS = 12
PHOTO_SIZE = (3280, 2464)  # full resolution of the V2.1 sensor
PHOTO_SETTLE_S = 0.5       # let exposure settle after switching to photo mode
THUMB_SIZE = (320, 240)

# Where photos are stored on the Pi. "~" means the home folder of the user
# running the program.
PHOTO_DIR = "~/tarlai/photos"

# ---------------------------------------------------------------------------
# Web server
# ---------------------------------------------------------------------------
WEB_HOST = "0.0.0.0"   # listen on every network interface (Wi-Fi included)
WEB_PORT = 8000
