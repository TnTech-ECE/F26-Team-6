"""Controlled lighting: Jetson-side control of the two LED strip drivers.

Reference implementation for the lighting subsystem. Not yet run on the dock's
Jetson; pin numbers must be set from the carrier board's documentation.
"""
import atexit
import signal
import sys
import threading
import time

import Jetson.GPIO as GPIO

CMD_A_PIN = None   # BOARD pin number for U1 IN (CMD_A), set from the carrier datasheet
CMD_B_PIN = None   # BOARD pin number for U2 IN (CMD_B), set from the carrier datasheet
HEARTBEAT_LIMIT_S = 1.5   # lights off if no validated heartbeat for this long
CHECK_PERIOD_S = 0.1


class Lights:
    """Drives CMD_A and CMD_B. Every exit path leaves both pins low."""

    def __init__(self, pin_a=CMD_A_PIN, pin_b=CMD_B_PIN):
        if pin_a is None or pin_b is None:
            raise ValueError("Set CMD_A_PIN and CMD_B_PIN from the carrier datasheet")
        self.pins = [pin_a, pin_b]
        self._lock = threading.Lock()
        self._last_beat = None
        self._stop = threading.Event()
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(self.pins, GPIO.OUT, initial=GPIO.LOW)
        atexit.register(self.close)
        signal.signal(signal.SIGTERM, self._on_signal)
        signal.signal(signal.SIGINT, self._on_signal)
        self._watch = threading.Thread(target=self._watchdog, daemon=True)
        self._watch.start()

    def feed(self):
        """Call once for every validated dock heartbeat."""
        with self._lock:
            self._last_beat = time.monotonic()

    def general(self):
        """GENERAL mode: both strips on. Refused without a fresh heartbeat."""
        with self._lock:
            fresh = self._last_beat is not None and time.monotonic() - self._last_beat < HEARTBEAT_LIMIT_S
            GPIO.output(self.pins, GPIO.HIGH if fresh else GPIO.LOW)
        return fresh

    def off(self):
        with self._lock:
            GPIO.output(self.pins, GPIO.LOW)

    def _watchdog(self):
        while not self._stop.wait(CHECK_PERIOD_S):
            with self._lock:
                stale = self._last_beat is None or time.monotonic() - self._last_beat >= HEARTBEAT_LIMIT_S
                if stale:
                    GPIO.output(self.pins, GPIO.LOW)
                    self._last_beat = None

    def _on_signal(self, signum, frame):
        self.close()
        sys.exit(0)

    def close(self):
        if self._stop.is_set():
            return
        self._stop.set()
        GPIO.output(self.pins, GPIO.LOW)
        GPIO.cleanup(self.pins)
