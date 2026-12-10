# Lighting Control

**What it does.** `lighting_control.py` drives the two lighting control lines (CMD_A, CMD_B) from the Jetson. Both pins start low. `general()` turns both strips on only while the dock heartbeat is fresh; `off()` turns them off. The inspection service calls `feed()` for every validated dock heartbeat, and a watchdog thread turns the strips off if no heartbeat arrives for 1.5 s. Normal exit, SIGTERM and SIGINT all leave both pins low. Not yet run on the dock's Jetson.

**Dependencies.** Python 3 and NVIDIA's `Jetson.GPIO` library (preinstalled on JetPack). `test_lighting_control.py` needs only Python 3.

**How to install.** Copy `lighting_control.py` next to the inspection service and set `CMD_A_PIN` and `CMD_B_PIN` (BOARD numbering) from the carrier datasheet, using pins that rest low or as inputs at boot. Run the inspection service under systemd with automatic restart so a crashed service comes back and sets both pins low:

```
[Service]
Restart=always
RestartSec=1
```

**How to run / use.**

```python
from lighting_control import Lights
lights = Lights()          # both pins low
lights.feed()              # on every validated dock heartbeat
lights.general()           # strips on (returns False if the heartbeat is stale)
lights.off()               # strips off
```

To check the logic on any computer: `python test_lighting_control.py`. It uses a stand-in for Jetson.GPIO and prints "Pass: ..." when all checks succeed. It does not test the Jetson's pins or the strips.
