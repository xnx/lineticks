"""The orbit of Halley's Comet, with a tick every year after perihelion and a
labelled tick every ten years. The ticks crowd together far from the Sun,
where the comet moves slowly (Kepler's second law)."""

import matplotlib.pyplot as plt
import numpy as np

from lineticks import LineTicks

# The semi-major axis (AU) and eccentricity of the comet's orbit.
a, e = 17.93, 0.9679
b = a * np.sqrt(1 - e**2)  # semi-minor axis, AU
P = a**1.5  # period, years, by Kepler's third law

# The orbit in its own plane, with the Sun at the origin and perihelion on the
# positive x-axis, as a function of the eccentric anomaly, E. Kepler's
# equation gives the time since perihelion, t, at each point.
E = np.linspace(0, 2 * np.pi, 2001)
x, y = a * (np.cos(E) - e), b * np.sin(E)
t = (E - e * np.sin(E)) * P / (2 * np.pi)

fig, ax = plt.subplots(figsize=(9, 3.6), layout="constrained")
(orbit,) = ax.plot(x, y)
ax.plot(0, 0, "o", c="orange")
LineTicks(orbit, np.arange(1, P), param=t, length=4, side="right")
LineTicks(orbit, np.arange(0, P, 10), param=t, labels="{:g} yr", length=8, side="right")
ax.set(aspect="equal", xlim=(-40, 3), ylim=(-7.5, 7.5))
ax.set_xlabel("$x$ / AU")
ax.set_ylabel("$y$ / AU")
plt.show()
