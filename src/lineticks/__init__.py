"""Tick marks and labels along a Matplotlib line.

A `LineTicks` artist draws tick marks along a plotted line, perpendicular to
the line as drawn, at chosen data points or at chosen values of a parameter
that increases along the line, such as time along a trajectory, with optional
labels. The ticks are computed whenever the figure is drawn, so they stay in
place when the axes are zoomed, panned or resized, when a layout engine moves
them, and when the figure is saved at any resolution.
"""

from importlib.metadata import version as _version

import numpy as np
from matplotlib import cbook, rcParams
from matplotlib.artist import Artist, allow_rasterization
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.transforms import Bbox, IdentityTransform

__all__ = ["LineTicks"]
__version__ = _version("lineticks")

# The sign of each tick's direction relative to the line's left-hand normal.
_SIDES = {"left": 1, "right": -1, "both": 1}
_ROTATIONS = ("horizontal", "tick", "line")
# A position within this fraction of a segment from a data point is taken to
# be at the data point.
_SNAP = 1e-9


def _unit_vectors(v):
    """The rows of v divided by their lengths: NaN for a row of zero length."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return v / np.hypot(v[:, 0], v[:, 1])[:, None]


def _vertex_normals(xy):
    """The unit normals to a polyline at its points, to the left of the
    direction in which the points run.

    At an interior point, the normal bisects the angle between the normals
    to the two segments that meet there; at an end, it is the normal to the
    end segment. Segments of zero length (repeated points) are passed over.
    The normal is NaN at a point that is not finite and at an isolated point,
    with no segment on either side of it, and, where the line turns back on
    itself, it is the normal to the incoming segment.

    Parameters
    ----------
    xy : (N, 2) array
        The points, in display coordinates.

    Returns
    -------
    (N, 2) array
    """
    xy = np.asarray(xy, dtype=float)
    n = len(xy)
    normals = np.full((n, 2), np.nan)
    if n < 2:
        return normals
    d = _unit_vectors(np.diff(xy, axis=0))
    k = np.arange(n - 1)
    ok = np.isfinite(d).all(axis=1)
    gap = ~np.isfinite(xy[:-1]).all(axis=1) | ~np.isfinite(xy[1:]).all(axis=1)
    # The last segment with a direction at or before each segment, and the
    # first at or after it, unless a gap in the line comes between.
    last_ok = np.maximum.accumulate(np.where(ok, k, -1))
    last_gap = np.maximum.accumulate(np.where(gap, k, -1))
    next_ok = np.minimum.accumulate(np.where(ok, k, n)[::-1])[::-1]
    next_gap = np.minimum.accumulate(np.where(gap, k, n)[::-1])[::-1]
    incoming = np.full((n, 2), np.nan)
    has_in = last_ok > last_gap
    incoming[1:][has_in] = d[last_ok[has_in]]
    outgoing = np.full((n, 2), np.nan)
    has_out = next_ok < next_gap
    outgoing[:-1][has_out] = d[next_ok[has_out]]

    tangent = np.where(np.isnan(incoming), 0, incoming) + np.where(
        np.isnan(outgoing), 0, outgoing
    )
    length = np.hypot(tangent[:, 0], tangent[:, 1])
    # Where the line turns back on itself, the two directions cancel.
    reverses = (length < 1e-9) & ~np.isnan(incoming[:, 0])
    tangent[reverses] = incoming[reverses]
    tangent = _unit_vectors(tangent)
    normals = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    normals[~np.isfinite(xy).all(axis=1)] = np.nan
    return normals


def _left_normals(xy, j, f):
    """The left-hand unit normals at positions given by segment index j and
    fraction f: the vertex normal at a data point (f = 0), and the segment's
    own normal between data points, where the line as drawn is straight."""
    normals = _vertex_normals(xy)[j]
    between = f > 0
    if between.any():
        seg = _unit_vectors(xy[j[between] + 1] - xy[j[between]])
        normals[between] = np.column_stack((-seg[:, 1], seg[:, 0]))
    return normals


def _locate(positions, param, n):
    """The segment index j and the fraction f along it of each position.

    Without param, positions are indices into the line's data (negative ones
    count from the end), and f is 0. With param, a strictly monotonic array of
    n values, the positions are values of param, interpolated linearly.
    """
    if param is None:
        idx = np.asarray(positions)
        if idx.size and not np.issubdtype(idx.dtype, np.integer):
            raise TypeError(
                "positions must be integer indices into the line's data,"
                " unless param is given"
            )
        idx = idx.astype(int)
        if idx.size and ((idx >= n) | (idx < -n)).any():
            raise IndexError(f"an index is out of range for a line of {n} points")
        return idx % max(n, 1), np.zeros(idx.shape)

    param = np.asarray(param, dtype=float)
    if len(param) != n:
        raise ValueError(f"param has {len(param)} values but the line has {n} points")
    values = np.asarray(positions, dtype=float)
    if n < 2:
        raise ValueError("a line of fewer than two points cannot be interpolated")
    step = np.diff(param)
    if (step > 0).all():
        p = param
    elif (step < 0).all():
        p, values = -param, -values
    else:
        raise ValueError("param must increase, or decrease, strictly along the line")
    if values.size and ((values < p[0]) | (values > p[-1])).any():
        raise ValueError("a position lies outside the range of param")
    j = np.clip(np.searchsorted(p, values, side="right") - 1, 0, n - 2)
    f = (values - p[j]) / (p[j + 1] - p[j])
    # Positions at, or within rounding error of, a data point are taken to be
    # at it, where the tick bisects the angle between the segments.
    at_end = f > 1 - _SNAP
    j, f = np.where(at_end, j + 1, j), np.where(at_end | (f < _SNAP), 0.0, f)
    return j, f


def _label_strings(labels, positions):
    """A list of strings from labels: None, a format string, a function or a
    sequence of strings."""
    positions = list(np.asarray(positions).ravel())
    if labels is None:
        return []
    if isinstance(labels, str):
        return [labels.format(v) for v in positions]
    if callable(labels):
        return [str(labels(v)) for v in positions]
    labels = [str(s) for s in labels]
    if len(labels) != len(positions):
        raise ValueError(f"{len(labels)} labels were given for {len(positions)} ticks")
    return labels


class LineTicks(Artist):
    """Tick marks, with optional labels, along a Matplotlib line.

    The ticks are perpendicular to the line as it is drawn, at chosen data
    points or at chosen values of a parameter that increases (or decreases)
    along the line. The artist is added to the line's axes when it is made.

    Parameters
    ----------
    line : `~matplotlib.lines.Line2D`
        The line to tick, already in an Axes (as returned by ``ax.plot``).
    positions : sequence
        Where to put the ticks: indices into the line's data (negative ones
        count from the end) or, if *param* is given, values of *param*.
    param : sequence of float, optional
        A value for each data point of the line, increasing or decreasing
        strictly along it, such as the time at each point of a trajectory.
        Ticks are placed at the *positions* by linear interpolation between
        the data points.
    labels : str, callable or sequence of str, optional
        The tick labels: a format string such as ``"{:g} s"``, applied to
        each position (the index, or the value of *param*); a function of the
        position that returns a string; or one string for each tick.
    length : float, default: :rc:`xtick.major.size`
        The length of the ticks, in points, from the edge of the line.
    side : {"left", "right", "both"}, default: "left"
        The side of the line on which to draw the ticks, looking along the
        direction in which its data run; "both" draws them across the line.
        Labels go on the left for "both".
    pad : float, default: :rc:`xtick.major.pad`
        The gap between the end of a tick and its label, in points.
    label_rotation : {"horizontal", "tick", "line"}, default: "horizontal"
        The labels are horizontal, or run along the tick or along the line,
        turned so as never to be upside down.
    label_props : dict, optional
        Properties of the labels' `~matplotlib.text.Text`, such as
        ``fontsize`` or ``color``. By default they are those of Matplotlib's
        major x-axis tick labels.
    **kwargs
        Properties of the ticks' `~matplotlib.collections.LineCollection`,
        such as ``color`` (by default the line's colour) or ``linewidth``
        (by default :rc:`xtick.major.width`).

    Attributes
    ----------
    ticks : `~matplotlib.collections.LineCollection`
        The tick marks.
    texts : list of `~matplotlib.text.Text`
        The labels, one for each tick, or empty.

    Notes
    -----
    The ticks are clipped as the line is. The labels are not clipped to the
    axes, so that a label beside a tick near the edge is not cut off, but a
    tick that is outside the axes has no label. Call ``set_clip_on(True)`` on
    the artist to clip the labels to the axes as well.
    """

    def __init__(
        self,
        line,
        positions,
        *,
        param=None,
        labels=None,
        length=None,
        side="left",
        pad=None,
        label_rotation="horizontal",
        label_props=None,
        **kwargs,
    ):
        super().__init__()
        if not isinstance(line, Line2D):
            raise TypeError(f"line must be a Line2D, not {type(line).__name__}")
        if line.axes is None:
            raise ValueError("the line must be in an Axes: plot it first")
        if side not in _SIDES:
            raise ValueError(f"side must be one of {list(_SIDES)}, not {side!r}")
        if label_rotation not in _ROTATIONS:
            raise ValueError(
                f"label_rotation must be one of {list(_ROTATIONS)},"
                f" not {label_rotation!r}"
            )
        self.line = line
        self.positions = np.asarray(positions).ravel()
        self.param = None if param is None else np.asarray(param, dtype=float)
        _locate(self.positions, self.param, len(line.get_xydata()))
        self.length = rcParams["xtick.major.size"] if length is None else length
        self.side = side
        self.pad = rcParams["xtick.major.pad"] if pad is None else pad
        self.label_rotation = label_rotation

        kwargs = cbook.normalize_kwargs(kwargs, LineCollection)
        if "c" in kwargs:
            kwargs["color"] = kwargs.pop("c")
        if not {"color", "colors", "edgecolor"} & kwargs.keys():
            kwargs["color"] = line.get_color()
        kwargs.setdefault("linewidth", rcParams["xtick.major.width"])
        kwargs.setdefault("capstyle", "butt")
        self.ticks = LineCollection([], transform=IdentityTransform(), **kwargs)

        labelcolor = rcParams["xtick.labelcolor"]
        if labelcolor == "inherit":
            labelcolor = rcParams["xtick.color"]
        props = {"fontsize": rcParams["xtick.labelsize"], "color": labelcolor}
        props.update(label_props or {})
        self.texts = [
            Text(
                0,
                0,
                s,
                transform=IdentityTransform(),
                horizontalalignment="center",
                verticalalignment="center",
                rotation_mode="anchor",
                **props,
            )
            for s in _label_strings(labels, self.positions)
        ]
        for child in self.get_children():
            child.stale_callback = self._child_stale

        self.set_zorder(line.get_zorder())
        line.axes.add_artist(self)
        # The labels may extend beyond the axes, so the artist is not clipped
        # to them and takes part in layout (constrained layout and
        # bbox_inches="tight").
        self.set_clip_on(False)

    def _child_stale(self, child, stale):
        if stale:
            self.stale = True

    def get_children(self):
        return [self.ticks, *self.texts]

    def set_figure(self, fig):
        super().set_figure(fig)
        for child in self.get_children():
            child.set_figure(fig)

    def _layout(self, renderer):
        """Compute the ticks' segments and place the labels, in display
        coordinates, for the figure as it is now drawn."""
        # Reading the view limits brings any pending autoscaling up to date,
        # which layout engines may ask for before the axes are drawn.
        self.axes.viewLim  # noqa: B018
        xy = self.line.get_transform().transform(self.line.get_xydata())
        j, f = _locate(self.positions, self.param, len(xy))
        if len(j):
            jn = np.minimum(j + 1, len(xy) - 1)
            points = xy[j] + f[:, None] * (xy[jn] - xy[j])
            normals = _SIDES[self.side] * _left_normals(xy, j, f)
        else:
            points = normals = np.empty((0, 2))

        valid = np.isfinite(points).all(axis=1) & np.isfinite(normals).all(axis=1)
        to_px = renderer.points_to_pixels
        edge = to_px(self.line.get_linewidth()) / 2
        tip = edge + to_px(self.length)
        if self.side == "both":
            start, end = points - tip * normals, points + tip * normals
        else:
            start, end = points + edge * normals, points + tip * normals
        segments = np.stack((start, end), axis=1)[valid]

        bbox = self.axes.bbox
        inside = (
            valid
            & (points[:, 0] >= bbox.x0 - 0.5)
            & (points[:, 0] <= bbox.x1 + 0.5)
            & (points[:, 1] >= bbox.y0 - 0.5)
            & (points[:, 1] <= bbox.y1 + 0.5)
        )
        if not self.texts:
            return segments, []
        gap = tip + to_px(self.pad)
        shown = []
        for text, p, nrm, show in zip(self.texts, points, normals, inside, strict=True):
            if not show:
                continue
            angle = 0.0
            if self.label_rotation != "horizontal":
                angle = np.degrees(np.arctan2(nrm[1], nrm[0]))
                if self.label_rotation == "line":
                    angle += 90
                angle = (angle + 90) % 180 - 90  # never upside down
            # The distance from the label's centre to the edge of its box,
            # along the tick, found in the label's own (unrotated) frame.
            text.set_rotation(0)
            extent = text.get_window_extent(renderer)
            w, h = extent.width, extent.height
            c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
            u, v = c * nrm[0] + s * nrm[1], -s * nrm[0] + c * nrm[1]
            with np.errstate(divide="ignore"):
                half = min(w / 2 / abs(u), h / 2 / abs(v))
            text.set_rotation(angle)
            text.set_position(p + (gap + half) * nrm)
            text.set_clip_on(self.get_clip_on())
            if self.get_clip_on():
                text.set_clip_box(bbox)
            shown.append(text)
        return segments, shown

    @allow_rasterization
    def draw(self, renderer):
        if not self.get_visible():
            return
        renderer.open_group("lineticks", gid=self.get_gid())
        segments, shown = self._layout(renderer)
        self.ticks.set_segments(segments)
        self.ticks.set_clip_on(self.line.get_clip_on())
        self.ticks.set_clip_box(self.line.get_clip_box())
        self.ticks.set_clip_path(self.line.get_clip_path())
        self.ticks.draw(renderer)
        for text in shown:
            text.draw(renderer)
        renderer.close_group("lineticks")
        self.stale = False

    def get_window_extent(self, renderer=None):
        """The bounding box of the ticks and labels, in display coordinates."""
        if renderer is None:
            renderer = self.figure._get_renderer()
        segments, shown = self._layout(renderer)
        boxes = [text.get_window_extent(renderer) for text in shown]
        # Ticks clipped to the axes, as the line is, add nothing beyond them.
        if len(segments) and not self.line.get_clip_on():
            pts = segments.reshape(-1, 2)
            boxes.append(Bbox([pts.min(axis=0), pts.max(axis=0)]))
        return Bbox.union(boxes) if boxes else Bbox.null()

    def get_tightbbox(self, renderer=None):
        if not self.get_visible():
            return None
        return self.get_window_extent(renderer)
