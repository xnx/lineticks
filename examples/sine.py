"""A sine curve with ticks below it at every other point and longer, red ones
at every tenth point."""

import matplotlib.pyplot as plt
import numpy as np

from lineticks import LineTicks

x = np.arange(0, 2 * np.pi, np.pi / 40)
y = np.sin(x)

fig, ax = plt.subplots()
(line,) = ax.plot(x, y)
LineTicks(line, range(0, len(x), 2), length=4, side="right", color="k")
LineTicks(line, range(0, len(x), 10), length=12, side="right", lw=2, color="r")
plt.show()
