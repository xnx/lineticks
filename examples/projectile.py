"""The trajectory of a projectile, with a labelled tick every second and a
small tick every 0.2 s of its flight."""

import matplotlib.pyplot as plt
import numpy as np

from lineticks import LineTicks

g = 9.81  # acceleration due to gravity, m s-2
v0, alpha = 40, np.radians(45)  # launch speed (m s-1) and angle

# The trajectory, at 100 times between launch and landing.
tmax = 2 * v0 * np.sin(alpha) / g
t = np.linspace(0, tmax, 100)
x = v0 * np.cos(alpha) * t
y = v0 * np.sin(alpha) * t - g * t**2 / 2

fig, ax = plt.subplots(layout="constrained")
(line,) = ax.plot(x, y, lw=2)
LineTicks(line, np.arange(1, tmax, 1), param=t, labels="{:g} s", length=6)
LineTicks(line, np.arange(0, tmax, 0.2), param=t, length=3)
ax.set_xlabel("$x$ / m")
ax.set_ylabel("$y$ / m")
plt.show()
