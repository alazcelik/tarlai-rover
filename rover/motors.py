"""
Track motors (TB6612FNG driver).

The driver's STBY, PWMA and PWMB pins are wired to 3.3 V, so the driver is always
on. Speed and direction come from the two IN pins of each channel:

    IN1  IN2   result
    PWM  LOW   forward, speed = duty
    LOW  PWM   reverse, speed = duty
    LOW  LOW   coast (stop)

gpiozero's Motor class does exactly this, so we use it.
"""

from gpiozero import Motor

import config


class Tracks:
    """Both tracks of the rover. Speeds are -1.0 (full reverse) .. +1.0 (full forward),
    where "full" already means the safe maximum (MOTOR_MAX_DUTY), never 100 %."""

    def __init__(self):
        # pwm=True so we can drive at part speed.
        self.left = Motor(forward=config.LEFT_MOTOR_IN1, backward=config.LEFT_MOTOR_IN2, pwm=True)
        self.right = Motor(forward=config.RIGHT_MOTOR_IN1, backward=config.RIGHT_MOTOR_IN2, pwm=True)
        self.left_speed = 0.0
        self.right_speed = 0.0
        self.stop()

    @staticmethod
    def _apply(motor, speed, invert):
        # Never trust the caller: clamp to -1..1 first.
        speed = max(-1.0, min(1.0, speed))
        if invert:
            speed = -speed
        # Scale by the cap so the motor never sees more than ~5.9 V.
        duty = abs(speed) * config.MOTOR_MAX_DUTY
        if duty < 0.01:
            motor.stop()          # both IN pins LOW = coast
        elif speed > 0:
            motor.forward(duty)   # PWM on IN1, IN2 LOW
        else:
            motor.backward(duty)  # IN1 LOW, PWM on IN2

    def set(self, left, right):
        """Set both track speeds (-1.0 .. 1.0 of the allowed maximum)."""
        self.left_speed = max(-1.0, min(1.0, left))
        self.right_speed = max(-1.0, min(1.0, right))
        self._apply(self.left, self.left_speed, config.INVERT_LEFT)
        self._apply(self.right, self.right_speed, config.INVERT_RIGHT)

    def set_left_duty(self, duty):
        """Used only by the test scripts: set the LEFT motor to a raw duty (-1..1)
        without the 0.70 scaling. Still refuses anything above the cap."""
        self.set(duty / config.MOTOR_MAX_DUTY, self.right_speed)

    def set_right_duty(self, duty):
        """Same as set_left_duty, for the right motor."""
        self.set(self.left_speed, duty / config.MOTOR_MAX_DUTY)

    @property
    def moving(self):
        return self.left_speed != 0.0 or self.right_speed != 0.0

    def stop(self):
        self.left.stop()
        self.right.stop()
        self.left_speed = 0.0
        self.right_speed = 0.0

    def close(self):
        # Stop first, then free the pins. Called when the program exits.
        self.stop()
        self.left.close()
        self.right.close()
