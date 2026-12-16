"""A circle marked like a clock face: a tick every minute, outside it, and a
labelled tick every five minutes."""

import matplotlib.pyplot as plt
import numpy as np

from lineticks import LineTicks

# The circle runs clockwise from 12 o'clock, so its outside is on the left.
minutes = np.linspace(0, 60, 361)
theta = np.pi / 2 - 2 * np.pi * minutes / 60
x, y = np.cos(theta), np.sin(theta)

fig, ax = plt.subplots()
ax.set_aspect("equal")
ax.axis("off")
(circle,) = ax.plot(x, y, c="k")
LineTicks(circle, np.arange(60), param=minutes, length=4)
LineTicks(circle, np.arange(5, 61, 5), param=minutes, length=10, lw=2, labels="{:g}")
plt.show()
