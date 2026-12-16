# Changelog

## 0.1.0 (16 December 2026)

The first release on PyPI. The single module `lineticks.py` of 2016 is rewritten as a package, and its `LineTicks` class as a Matplotlib artist that computes its ticks whenever the figure is drawn.

### Fixed

- Any change of the axes' limits, and any resize, raised `AttributeError: 'ArtistList' object has no attribute 'remove'` with Matplotlib 3.7 or later (modifying `Axes.lines` was deprecated in Matplotlib 3.5).
- Ticks were drawn in the wrong place by a layout engine such as constrained layout (#2), in a figure saved at a resolution other than the screen's (#3), and on a high-resolution screen, because their positions were fixed in pixels when they were made.
- Making a `LineTicks` turned off autoscaling on the axes, which, since Matplotlib's autoscaling became lazy, left the limits at (0, 1) unless they had already been set.
- Repeated points and a line that turns back on itself gave a division by zero; a negative index took the direction from the wrong end of the line; the number of labels was not checked.

### Changed

- The signature is now `LineTicks(line, positions, *, param=None, labels=None, length=None, side="left", pad=None, label_rotation="horizontal", label_props=None, **kwargs)`. `idx` is `positions`, `label` is `labels`, and `direction=1` or `-1` is `side="left"` or `"right"`; all but `line` and `positions` are keyword-only.
- The tick length is in points rather than pixels, and is measured from the edge of the line rather than its centre. The default length, width and label gap are those of Matplotlib's major x-axis ticks.
- Labels are placed at a gap of `pad` beyond the end of their tick, measured along it, rather than at three times the tick length; they are no longer clipped to the axes, but a tick outside the axes has no label, and labels take part in constrained layout and `bbox_inches="tight"`.
- The ticks are one `LineCollection` rather than one `Line2D` each.

### Added

- `param`, to place ticks at values of a parameter that varies along the line, by linear interpolation between the data points.
- Labels from a format string or a function of the position.
- `side="both"`, for ticks across the line; `pad`; `label_rotation`, to run the labels along the tick or the line; `label_props`, for the labels' text properties.
- Tests, and examples of a projectile's trajectory, the orbit of Halley's Comet, a clock face and a sine curve.
