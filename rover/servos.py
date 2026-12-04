"""
Pan, tilt and lift servos (3 x MG90S).

You set a TARGET pulse width; a background loop (see controller.py) calls step()
every 20 ms, which moves each servo a small amount towards its target. That keeps
movements smooth and stops all three servos pulling a big current spike at once.

Two drivers are supported:
  * pigpio  - preferred, jitter-free pulses (needs the pigpiod daemon running)
  * gpiozero - fallback when pigpio is not available (works, a little jitter)
"""

import threading
import time

import config


class _PigpioBackend:
    def __init__(self):
        import pigpio  # imported here so the program still runs if pigpio is missing
        self.pi = pigpio.pi()
        if not self.pi.connected:
            raise RuntimeError("pigpiod daemon is not running")
        self.name = "pigpio"

    def write(self, gpio, us):
        self.pi.set_servo_pulsewidth(gpio, us)

    def release(self, gpio):
        self.pi.set_servo_pulsewidth(gpio, 0)  # 0 = stop sending pulses

    def close(self):
        self.pi.stop()


class _GpiozeroBackend:
    def __init__(self):
        from gpiozero import Servo
        self._Servo = Servo
        self.servos = {}
        self.name = "gpiozero"

    def write(self, gpio, us):
        if gpio not in self.servos:
            # Map the full 500-2500 us range onto gpiozero's -1..+1 value,
            # so value = (us - 1500) / 1000.
            self.servos[gpio] = self._Servo(
                gpio, initial_value=None,
                min_pulse_width=0.0005, max_pulse_width=0.0025, frame_width=0.02)
        self.servos[gpio].value = (us - 1500) / 1000.0

    def release(self, gpio):
        if gpio in self.servos:
            self.servos[gpio].value = None  # stop sending pulses

    def close(self):
        for servo in self.servos.values():
            servo.close()


class _Servo:
    """One servo: its pin, its safe limits, where it is and where it should go."""

    def __init__(self, name, pin, min_us, max_us, start_us):
        self.name = name
        self.pin = pin
        self.min_us = min_us
        self.max_us = max_us
        self.current_us = start_us
        self.target_us = start_us

    def clamp(self, us):
        return max(self.min_us, min(self.max_us, int(us)))


class Servos:
    def __init__(self, use_pigpio=config.USE_PIGPIO):
        self.backend = None
        if use_pigpio:
            try:
                self.backend = _PigpioBackend()
            except Exception as error:  # not installed, or daemon not running
                print(f"[servos] pigpio not available ({error}), using gpiozero instead")
        if self.backend is None:
            self.backend = _GpiozeroBackend()
        print(f"[servos] driver: {self.backend.name}")

        lift_start = config.LIFT_UP_US if config.LIFT_START == "up" else config.LIFT_DOWN_US
        lift_low = min(config.LIFT_UP_US, config.LIFT_DOWN_US)
        lift_high = max(config.LIFT_UP_US, config.LIFT_DOWN_US)

        self.servos = {
            "pan": _Servo("pan", config.PAN_PIN, config.PAN_MIN_US, config.PAN_MAX_US, config.PAN_CENTER_US),
            "tilt": _Servo("tilt", config.TILT_PIN, config.TILT_MIN_US, config.TILT_MAX_US, config.TILT_CENTER_US),
            "lift": _Servo("lift", config.LIFT_PIN, lift_low, lift_high, lift_start),
        }
        self.lift_position = config.LIFT_START
        self._lock = threading.Lock()

        # At power-up we cannot know where each servo is, so the first pulse makes it
        # jump to its start position. Do them ONE AT A TIME so the jumps don't add up.
        for servo in self.servos.values():
            self.backend.write(servo.pin, servo.current_us)
            time.sleep(0.4)

    def set_target(self, name, us):
        """Ask a servo to move (smoothly) to a pulse width. Out-of-range values are clamped."""
        with self._lock:
            servo = self.servos[name]
            servo.target_us = servo.clamp(us)

    def center(self):
        self.set_target("pan", config.PAN_CENTER_US)
        self.set_target("tilt", config.TILT_CENTER_US)

    def set_lift(self, position):
        if position not in ("up", "down"):
            raise ValueError("lift position must be 'up' or 'down'")
        self.lift_position = position
        self.set_target("lift", config.LIFT_UP_US if position == "up" else config.LIFT_DOWN_US)

    def step(self):
        """Move every servo up to SERVO_STEP_US closer to its target. Call every 20 ms."""
        with self._lock:
            for servo in self.servos.values():
                diff = servo.target_us - servo.current_us
                if diff == 0:
                    continue
                move = max(-config.SERVO_STEP_US, min(config.SERVO_STEP_US, diff))
                servo.current_us += move
                self.backend.write(servo.pin, servo.current_us)

    def positions(self):
        with self._lock:
            return {name: s.current_us for name, s in self.servos.items()}

    def targets(self):
        with self._lock:
            return {name: s.target_us for name, s in self.servos.items()}

    def close(self):
        # Stop sending pulses so the servos go limp instead of buzzing.
        for servo in self.servos.values():
            try:
                self.backend.release(servo.pin)
            except Exception:
                pass
        self.backend.close()
