"""Checks lighting_control.py logic on any computer, using a fake Jetson.GPIO."""
import sys, time, types

state = {}
fake = types.ModuleType("Jetson.GPIO")
fake.BOARD, fake.OUT, fake.HIGH, fake.LOW = "BOARD", "OUT", 1, 0
fake.setmode = lambda m: None
def setup(pins, mode, initial):
    for p in pins: state[p] = initial
def output(pins, v):
    for p in pins: state[p] = v
fake.setup, fake.output = setup, output
fake.cleanup = lambda pins=None: None
jetson = types.ModuleType("Jetson"); jetson.GPIO = fake
sys.modules["Jetson"], sys.modules["Jetson.GPIO"] = jetson, fake

import lighting_control as lc
L = lc.Lights(11, 13)
assert state == {11: 0, 13: 0}, "pins must start low"
assert not L.general() and state[11] == 0, "no heartbeat: lights refused"
L.feed(); assert L.general() and state == {11: 1, 13: 1}, "fresh heartbeat: lights on"
for _ in range(10):
    time.sleep(0.5); L.feed()
assert state == {11: 1, 13: 1}, "steady heartbeat keeps lights on"
t0 = time.monotonic()
while state[11] == 1 and time.monotonic() - t0 < 3: time.sleep(0.01)
dt = time.monotonic() - t0
assert state == {11: 0, 13: 0} and dt < 2.0, f"heartbeat loss: off in {dt:.2f} s"
assert not L.general(), "stale heartbeat: lights stay off"
L.feed(); L.general(); L.close()
assert state == {11: 0, 13: 0}, "close leaves pins low"
print(f"Pass: start low, refuse without heartbeat, stay on with heartbeat, off {dt:.2f} s after heartbeat loss, low on close.")
