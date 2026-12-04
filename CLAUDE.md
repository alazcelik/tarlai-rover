# tarlAI rover - hardware reference

This file describes the real, already-built hardware. Treat every pin number and limit here as fixed:
the wiring is soldered, so code must follow it. When something here conflicts with a library default or an
online tutorial, this file wins.

## Robot

- Tracked agricultural rover: two tracks (left and right), each driven by one 6 V "TT" gear motor.
- A pan-tilt head (2 servos) and a third "lift" servo that only needs to move between an UP and a DOWN position.
- A soil moisture probe that is read through an ADC.
- Brain: **Raspberry Pi Zero 2 W** running Raspberry Pi OS Lite, Python 3. It sits face-down on a 2x20 socket on a
  hand-wired perfboard ("motherboard").

## Parts

| Part | Role |
|---|---|
| Raspberry Pi Zero 2 W | Controller |
| TB6612FNG dual motor driver breakout | Drives both track motors |
| ADS1115 16-bit I2C ADC breakout | Reads the soil sensor (analog) |
| 3 x MG90S micro servo | Pan, tilt, lift |
| Resistive soil moisture probe + LM393 comparator module (pins VCC, GND, DO, AO) | Soil moisture |
| 2 x MP1584 buck converter | #1 = 5 V for the Pi, #2 = 5 V for the servos |
| 2S 18650 Li-ion pack (6.0-8.4 V, nominal 7.4 V) + power switch | Power |
| 2 x 470 uF 16 V electrolytic (C1 on battery, C2 on servo 5 V) | Smoothing |

## Power

```
2S pack (6.0-8.4 V) --switch--> BAT+ --+--> TB6612 VM          (motors run straight from the battery)
                                       +--> MP1584 #1 --5.1 V--> Pi pins 2 + 4
                                       +--> MP1584 #2 --5.0 V--> servo + pins (x3)
Pi pin 1 (3.3 V) --> TB6612 VCC, STBY, PWMA, PWMB, ADS1115 VDD
All grounds are common.
```

- The motors are 6 V motors on an up-to-8.4 V battery: **never exceed 70 % PWM duty** on a motor (0.70 * 8.4 V = 5.9 V).
- Battery voltage is **not** measured (no divider fitted). ADS1115 A1-A3 are free if one is added later.
- The Pi is powered through its 5 V header pins, not USB. Never tell the user to plug USB power in while the battery is on.

## Raspberry Pi pin map (BCM numbering)

| BCM GPIO | Physical pin | Function | Connected to | Notes |
|---|---|---|---|---|
| GPIO23 | 16 | Left motor IN1 | TB6612 AIN1 | PWM output |
| GPIO24 | 18 | Left motor IN2 | TB6612 AIN2 | PWM output |
| GPIO18 | 12 | Right motor IN1 | TB6612 BIN1 | PWM output |
| GPIO25 | 22 | Right motor IN2 | TB6612 BIN2 | PWM output |
| GPIO12 | 32 | Servo 1 PAN signal | MG90S #1 | 50 Hz servo pulses |
| GPIO20 | 38 | Servo 2 TILT signal | MG90S #2 | 50 Hz servo pulses |
| GPIO16 | 36 | Servo 3 LIFT signal | MG90S #3 | 50 Hz servo pulses, two positions only |
| GPIO2 | 3 | I2C1 SDA | ADS1115 SDA | I2C bus 1 |
| GPIO3 | 5 | I2C1 SCL | ADS1115 SCL | I2C bus 1 |
| GPIO21 | 40 | Soil sensor power | Soil module VCC | Output HIGH = sensor on (supplies its few mA directly) |
| 3.3 V | 1 | Logic power | TB6612 VCC/STBY/PWMA/PWMB, ADS1115 VDD | |
| 5 V | 2, 4 | Pi supply in | MP1584 #1 | |
| GND | 34 | Ground | Common ground | |

Not connected to anything (free for future use, but there is no wiring to them on the board):
GPIO4, 5, 6, 13, 17, 19, 22, 26, 27, GPIO14/15 (UART), GPIO7-11 (SPI). Do not use GPIO2/3 for anything except I2C.

Note: this pin map differs from an earlier draft (which used GPIO27/22 for the right motor, GPIO13 for tilt,
GPIO18 for lift and GPIO17 for soil power). The table above is the one that was actually built.

## TB6612FNG motor driver

- Left track = channel A (AO1/AO2), right track = channel B (BO1/BO2).
- STBY, PWMA and PWMB are hard-wired to 3.3 V, so the driver is always enabled and speed is controlled by
  PWM on the IN pins:

| IN1 | IN2 | Result |
|---|---|---|
| PWM | LOW | Forward, speed = duty |
| LOW | PWM | Reverse, speed = duty |
| LOW | LOW | Coast (stop) |
| HIGH | HIGH | Short brake |

- With gpiozero: `Motor(forward=23, backward=24)` (left) and `Motor(forward=18, backward=25)` (right). Scale every
  speed by the 0.70 cap.
- Which way is "forward" depends on how the motor wires were soldered. Provide `INVERT_LEFT` / `INVERT_RIGHT`
  settings instead of asking the user to swap wires.
- At boot GPIO 9-27 are pulled low, so both motors start stopped. Always stop the motors when a program exits or
  crashes (try/finally plus SIGINT/SIGTERM handlers), and stop them if a remote-control link goes quiet (watchdog).

## Servos (3 x MG90S, 5 V from MP1584 #2, 3.3 V signal)

- PAN = GPIO12, TILT = GPIO20, LIFT = GPIO16. 50 Hz, pulse width roughly 500-2500 us, centre 1500 us.
- Pulse limits for each servo must be calibrated on the real robot (the pan-tilt head may hit its own limits).
  Until calibrated, keep pulses between 1000 and 2000 us. Put calibrated min/max/centre in one config file.
- LIFT only needs `LIFT_UP_US` and `LIFT_DOWN_US`.
- Preferred driver: pigpio (`pigpiod` daemon, `pi.set_servo_pulsewidth(gpio, us)`; 0 = release). It gives
  jitter-free pulses on any GPIO. If pigpio is not installable on the OS version, fall back to gpiozero
  `AngularServo` with the lgpio pin factory (works, but a little jitter).
- Do not slam all three servos at once: move them in small steps or one after another to limit current spikes.

## ADS1115 ADC

- I2C bus 1, address **0x48** (ADDR is tied to GND). `i2cdetect -y 1` must show `48`.
- A0 = soil sensor analog output (0-3.3 V). A1, A2, A3 and ALRT are unconnected; ignore them.
- Use gain 1 (+/-4.096 V range). Library: `adafruit-circuitpython-ads1x15` (needs Blinka) or plain `smbus2`.

## Soil sensor (resistive probe + LM393 module)

- Power it only while reading, to stop the probe corroding: GPIO21 HIGH, wait ~100 ms, take several A0 samples
  and average them, GPIO21 LOW. Never leave it powered continuously.
- Resistive modules usually give a HIGHER voltage when DRY and lower when wet. Calibrate `SOIL_DRY_V` (probe in
  air) and `SOIL_WET_V` (probe in a glass of water) and map linearly to 0-100 %.
- The DO (digital) pin is not connected.

## Camera (Raspberry Pi Camera Module V2.1)

- Sony IMX219, 8 MP (stills up to 3280x2464). Connected to the Pi Zero 2 W's CSI connector with the narrow
  22-pin ribbon cable. Uses no GPIO pins.
- Library: `picamera2` (`sudo apt install python3-picamera2`). The old `picamera` library does not work on current
  Raspberry Pi OS. Check detection with `rpicam-hello --list-cameras` (should list `imx219`).
- The Pi Zero 2 W has 512 MB RAM: stream at low resolution (640x480 MJPEG) and only switch to full resolution for a
  single photo. No computer vision runs on the Pi; leaf analysis runs on the computer (`desktop/`).

## Software setup

- Raspberry Pi OS Lite, I2C enabled (`sudo raspi-config` -> Interface Options -> I2C).
- `sudo apt install python3-gpiozero python3-lgpio i2c-tools python3-venv` (+ `pigpio python3-pigpio` if available).
- Python venv created with `--system-site-packages` so the apt GPIO packages are visible.

## How I want the code organised

- `config.py`: every pin number, the 0.70 motor cap, servo calibration values, soil calibration values. No pin
  numbers anywhere else.
- `motors.py`, `servos.py`, `soil.py`: one small class each.
- `tests/`: one tiny script per part that can be run alone and does something visible and safe:
  left motor at 30 % for 1 s each way, right motor the same, each servo to centre then slowly to its limits,
  soil sensor printing voltage and % once a second, `i2c_check` that confirms 0x48.
- `main.py`: the real robot program, plus a systemd service file to start it at boot.
- Keep it beginner-readable: comments that explain WHY, no clever tricks.

## Wiring reference (for debugging only)

Perfboard hole names: column letter A-Z (left to right, seen from the component side) + row number 1-31
(row 1 is the edge under the Pi). Useful for continuity checks with a multimeter.

| Net | Meaning | Every pin on this net [hole] |
|---|---|---|
| `BAT+` | Battery + after the switch (6.0-8.4 V) | Battery + [A22], MP1584 #1 (Pi 5 V) IN+ [B23], MP1584 #2 (servo 5 V) IN+ [K29], TB6612FNG VM [B13], C1 470uF + [S22] |
| `GND` | Common ground | Battery - [A30], Pi physical pin 34 (GND) [U9], MP1584 #1 (Pi 5 V) IN- [E23], MP1584 #1 (Pi 5 V) OUT- [E29], MP1584 #2 (servo 5 V) IN- [H29], MP1584 #2 (servo 5 V) OUT- [H23], TB6612FNG GND [B15], TB6612FNG GND [B20], TB6612FNG GND [H20], ADS1115 GND [U14], ADS1115 ADDR [R14], Servo 1 pan - [N25], Servo 2 tilt - [N27], Servo 3 lift - [N29], Soil sensor module GND [X20], C1 470uF - [U22], C2 470uF - [U27] |
| `5V_PI` | 5 V for the Pi (MP1584 #1, set to 5.1 V) | MP1584 #1 (Pi 5 V) OUT+ [B29], Pi physical pin 2 (5V) [E9], Pi physical pin 4 (5V) [F9] |
| `5V_SERVO` | 5 V for the servos (MP1584 #2) | MP1584 #2 (servo 5 V) OUT+ [K23], Servo 1 pan + [O25], Servo 2 tilt + [O27], Servo 3 lift + [O29], C2 470uF + [S27] |
| `3V3` | 3.3 V from the Pi (pin 1) | Pi physical pin 1 (3V3) [E8], ADS1115 VDD [V14], TB6612FNG VCC [B14], TB6612FNG STBY [H16], TB6612FNG PWMA [H13], TB6612FNG PWMB [H19] |
| `AIN1` | Left motor direction A (GPIO23) | Pi physical pin 16 (GPIO23) [L9], TB6612FNG AIN1 [H15] |
| `AIN2` | Left motor direction B (GPIO24) | Pi physical pin 18 (GPIO24) [M9], TB6612FNG AIN2 [H14] |
| `BIN1` | Right motor direction A (GPIO18) | Pi physical pin 12 (GPIO18) [J9], TB6612FNG BIN1 [H17] |
| `BIN2` | Right motor direction B (GPIO25) | Pi physical pin 22 (GPIO25) [O9], TB6612FNG BIN2 [H18] |
| `PAN` | Pan servo signal (GPIO12) | Pi physical pin 32 (GPIO12) [T9], Servo 1 pan S [P25] |
| `TILT` | Tilt servo signal (GPIO20) | Pi physical pin 38 (GPIO20) [W9], Servo 2 tilt S [P27] |
| `LIFT` | Lift servo signal (GPIO16) | Pi physical pin 36 (GPIO16) [V9], Servo 3 lift S [P29] |
| `SDA` | I2C data (GPIO2) | Pi physical pin 3 (SDA) [F8], ADS1115 SDA [S14] |
| `SCL` | I2C clock (GPIO3) | Pi physical pin 5 (SCL) [G8], ADS1115 SCL [T14] |
| `SOIL_PWR` | Soil sensor power, switched by GPIO21 | Pi physical pin 40 (GPIO21) [X9], Soil sensor module VCC [W20] |
| `SOIL_AO` | Soil sensor analog output -> ADS1115 A0 | Soil sensor module AO [Z20], ADS1115 A0 [P14] |
| `MOT_L1` | Left motor terminal 1 | TB6612FNG AO1 [B16], left motor wire 1 [A16] |
| `MOT_L2` | Left motor terminal 2 | TB6612FNG AO2 [B17], left motor wire 2 [A17] |
| `MOT_R1` | Right motor terminal 1 | TB6612FNG BO1 [B19], right motor wire 1 [A19] |
| `MOT_R2` | Right motor terminal 2 | TB6612FNG BO2 [B18], right motor wire 2 [A18] |

Some pins are joined on the modules themselves rather than by a wire: the three TB6612 GND pins, and IN- / OUT- of
each MP1584.

## Hardware design files

Every hardware design is in `hardware/`, versioned, split into two areas that are worked on in separate chats:

- `hardware/3d_design/`: chassis body and other printed parts. Start with `hardware/3d_design/README.md`.
- `hardware/pcb_design/`: perfboard as built and the not-yet-ordered PCB v1.0. Start with
  `hardware/pcb_design/README.md`.

Each area has its own `CLAUDE.md` with scope rules. Where they meet (board outline, mounting holes, battery
position) is in `hardware/README.md` -> "Shared interface". The PCB keeps exactly the pin map above.

## Project memory

Who the owner is, how they like to work, how the project got here and which mistakes not to repeat:

@PROJECT_MEMORY.md
