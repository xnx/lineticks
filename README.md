# lineticks

[![PyPI](https://img.shields.io/pypi/v/lineticks)](https://pypi.org/project/lineticks/)
[![Python versions](https://img.shields.io/pypi/pyversions/lineticks)](https://pypi.org/project/lineticks/)
[![CI](https://github.com/xnx/lineticks/actions/workflows/ci.yml/badge.svg)](https://github.com/xnx/lineticks/actions/workflows/ci.yml)

Tick marks and labels along a Matplotlib line, at chosen data points or at chosen values of a parameter that varies along the line, such as the time along a trajectory. The ticks are perpendicular to the line as it is drawn, and are computed whenever the figure is drawn, so they stay in place when the axes are zoomed, panned or resized, when a layout engine moves them, and when the figure is saved at any resolution.

![The trajectory of a projectile, with a small tick every 0.2 s of its flight and a longer, labelled tick every second](https://raw.githubusercontent.com/xnx/lineticks/master/examples/projectile.png)

## Installation

```bash
pip install lineticks
```

It needs Python 3.10 or later, Matplotlib 3.8 or later and NumPy.

## Usage

`LineTicks(line, positions, ...)` adds ticks to a `Line2D`, such as one returned by `ax.plot`. Without `param`, the positions are indices into the line's data; with `param`, a value for each data point that increases (or decreases) along the line, they are values of `param`, and the ticks are placed between the data points by linear interpolation. The figure above is drawn by [`examples/projectile.py`](examples/projectile.py):

```python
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
```

The ticks are made in the colour of the line and, by default, with the length, width and gap to their labels of Matplotlib's major x-axis ticks. They are drawn on the left of the line, looking along the direction in which its data run, unless `side` is `"right"` or `"both"`. A closed curve that runs anticlockwise has its outside on the right, as in [`examples/halley.py`](examples/halley.py), which ticks the orbit of Halley's Comet every year after perihelion:

![The elliptical orbit of Halley's Comet, with a tick every year after perihelion: the ticks are far apart near the Sun and crowded together at the far end of the orbit, where the comet moves slowly](https://raw.githubusercontent.com/xnx/lineticks/master/examples/halley.png)

The other examples are a clock face ([`examples/circle.py`](examples/circle.py)) and a sine curve with ticks at its data points ([`examples/sine.py`](examples/sine.py)).

## Arguments

| Argument | Default | Meaning |
| --- | --- | --- |
| `line` | | The `Line2D` to tick, already in an Axes. |
| `positions` | | Indices into the line's data (negative ones count from the end) or, with `param`, values of `param`. |
| `param` | `None` | A value for each data point, strictly increasing or decreasing along the line. |
| `labels` | `None` | A format string such as `"{:g} s"`, applied to each position; a function of the position that returns a string; or a sequence of strings, one for each tick. |
| `length` | `rcParams["xtick.major.size"]` | The length of the ticks, in points, from the edge of the line. |
| `side` | `"left"` | `"left"`, `"right"` or `"both"` (across the line, with the labels on the left). |
| `pad` | `rcParams["xtick.major.pad"]` | The gap between the end of a tick and its label, in points. |
| `label_rotation` | `"horizontal"` | `"horizontal"`, or `"tick"` or `"line"` to run the labels along the tick or along the line, never upside down. |
| `label_props` | `None` | A dictionary of `Text` properties for the labels, such as `fontsize` or `color`. |
| `**kwargs` | | `LineCollection` properties for the ticks, such as `color`, `linewidth` (`lw`) or `alpha`. |

All but `line` and `positions` must be given by keyword. The `LineTicks` object is a Matplotlib artist, which is added to the line's axes when it is made: its `ticks` attribute is the `LineCollection` of tick marks and its `texts` attribute the list of labels, for further styling, and `remove()` takes it off the axes.

The ticks are clipped as the line is. The labels are not clipped to the axes, so that a label beside a tick near the edge is not cut off, and they take part in constrained layout and in `savefig(bbox_inches="tight")`; a tick outside the axes has no label. `set_clip_on(True)` on the artist clips the labels to the axes as well.

## Method

The ticks are computed in display coordinates, since a tick perpendicular to the line in data coordinates is not perpendicular to it as drawn unless the axes have equal scales. At a data point, the tick bisects the angle between the normals to the two segments that meet there; between data points, it is normal to the segment, which is straight as drawn. Segments of zero length (repeated points) are passed over, and a gap in the line (a point that is NaN) has no ticks at its edge.

The ticks are recomputed each time the figure is drawn, from the line's data and the axes as they are then, because only then are the display coordinates of the line known: a layout engine moves the axes, `savefig` may draw at another resolution, and a high-resolution screen draws at twice the figure's nominal resolution. Their lengths and gaps are in points, so a figure looks the same at any resolution. Each label is placed so that the gap between the end of its tick and the edge of the label's box, measured along the tick, is `pad`.

Matplotlib's own [`TickedStroke`](https://matplotlib.org/stable/gallery/misc/tickedstroke_demo.html) path effect draws evenly spaced ticks, without labels, along a line, as used to mark the side of a boundary that is not allowed. The method is described further in the blog post [Adding ticks to a Matplotlib line](https://scipython.com/blog/adding-ticks-to-a-matplotlib-line/).

## Development

```bash
uv run pytest
uvx ruff check . && uvx ruff format --check .
```

The changes from one version to the next are listed in [`CHANGELOG.md`](CHANGELOG.md).

## Licence

Apache 2.0: see [`LICENSE`](LICENSE).
