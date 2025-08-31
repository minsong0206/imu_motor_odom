#!/usr/bin/env python3
# six-motor L298N driver for ROS2 console_script
import time
try:
    import RPi.GPIO as GPIO
    _ON_PI = True
except Exception:
    _ON_PI = False
    print('[motor_driver] RPi.GPIO 미탑재 환경(PC) - 더미 동작')

# === 사용자 파라미터 ===
PWM_HZ          = 1000
MIN_DUTY        = 20
SWITCH_DEADTIME = 0.03
COAST_STOP      = True

# (ENA, IN1, IN2) - BCM
MOTOR_PINS = [
    (26, 19, 13),  # M1
    (11,  6,  5),  # M2
    (17, 27, 22),  # M3
    (18, 14, 15),  # M4
    (23, 25, 12),  # M5
    (21, 16, 20),  # M6
]

# 좌우 대칭 보정
MOTOR_INVERT = [False, False, False, True, False, False]

class _Motor:
    def __init__(self, ena, in1, in2, invert=False):
        self.ena, self.in1, self.in2 = ena, in1, in2
        self.invert = invert
        if _ON_PI:
            GPIO.setup(self.ena, GPIO.OUT)
            GPIO.setup(self.in1, GPIO.OUT, initial=GPIO.LOW)
            GPIO.setup(self.in2, GPIO.OUT, initial=GPIO.LOW)
            self.pwm = GPIO.PWM(self.ena, PWM_HZ)
            self.pwm.start(0)
        else:
            self.pwm = 'dummy'
        self._last_forward = None
        self._last_duty = 0

    def _apply_dir(self, forward: bool):
        fwd = (not forward) if self.invert else forward
        if _ON_PI:
            GPIO.output(self.in1, GPIO.HIGH if fwd else GPIO.LOW)
            GPIO.output(self.in2, GPIO.LOW  if fwd else GPIO.HIGH)

    def set(self, speed_pct: int, forward: bool):
        duty = max(0, min(100, int(speed_pct)))
        if 0 < duty < MIN_DUTY:
            duty = MIN_DUTY
        direction_changed = (self._last_forward is not None and self._last_forward != forward)

        if _ON_PI:
            if direction_changed and self._last_duty != 0:
                self.pwm.ChangeDutyCycle(0)
                GPIO.output(self.in1, GPIO.LOW)
                GPIO.output(self.in2, GPIO.LOW)
                time.sleep(SWITCH_DEADTIME)
                self._apply_dir(forward)
            else:
                self._apply_dir(forward)
            self.pwm.ChangeDutyCycle(duty)
        else:
            print(f'[motor_driver] set forward={forward} duty={duty} invert={self.invert}')
        self._last_forward = forward
        self._last_duty = duty

    def stop(self, brake: bool = False):
        if _ON_PI:
            self.pwm.ChangeDutyCycle(0)
            if brake:
                GPIO.output(self.in1, GPIO.HIGH)
                GPIO.output(self.in2, GPIO.HIGH)
            else:
                GPIO.output(self.in1, GPIO.LOW)
                GPIO.output(self.in2, GPIO.LOW)
        else:
            print(f'[motor_driver] stop(brake={brake})')
        self._last_duty = 0

    def cleanup(self):
        try:
            self.stop(False)
            if _ON_PI and self.pwm:
                self.pwm.stop()
        except Exception:
            pass

class SixMotorDriver:
    def __init__(self, pins, invert_flags):
        if _ON_PI:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
        self.motors = [_Motor(ena, in1, in2, inv) for (ena, in1, in2), inv in zip(pins, invert_flags)]
        self._last_forward_all = True
        self._last_duty_all = 0

    def set_all(self, speed, forward):
        for m in self.motors:
            m.set(speed, forward)
        self._last_forward_all = forward
        self._last_duty_all = speed

    def forward(self, duty=50):
        self.set_all(duty, True)

    def backward(self, duty=50):
        self.set_all(duty, False)

    def stop(self, brake=not COAST_STOP):
        for m in self.motors:
            m.stop(brake)
        self._last_duty_all = 0

    def test_one(self, idx, speed=50, forward=True, sec=1.0):
        for i, m in enumerate(self.motors):
            if i == idx: m.set(speed, forward)
            else:        m.stop(False)
        time.sleep(sec)
        self.stop()

    def cleanup(self):
        for m in self.motors:
            m.cleanup()
        if _ON_PI:
            GPIO.cleanup()

# global wrapper (cmdvel_to_motor와 호환)
_driver = None

def setup():
    global _driver
    if _driver is None:
        _driver = SixMotorDriver(MOTOR_PINS, MOTOR_INVERT)
    return _driver

def set_speed(handle, duty):
    drv = handle or _driver or setup()
    forward = getattr(drv, '_last_forward_all', True)
    drv.set_all(duty, forward)

def forward(handle, duty=50):
    (handle or _driver or setup()).forward(duty)

def backward(handle, duty=50):
    (handle or _driver or setup()).backward(duty)

def stop(handle=None):
    (handle or _driver or setup()).stop()

def test_one(index, speed=50, forward_dir=True, sec=1.0):
    ( _driver or setup() ).test_one(index, speed, forward_dir, sec)

def main():
    drv = setup()
    try:
        print('[motor_driver] 전진 2초'); drv.forward(60); time.sleep(2.0)
        print('[motor_driver] 정지 1초'); drv.stop();     time.sleep(1.0)
        print('[motor_driver] 후진 2초'); drv.backward(60); time.sleep(2.0)
        print('[motor_driver] 정지');     drv.stop();     time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        drv.cleanup()
        print('[motor_driver] GPIO 정리 완료')
