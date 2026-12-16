import io

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.lines import Line2D
from numpy.testing import assert_allclose

from lineticks import LineTicks, _locate, _vertex_normals

DPI = 100
PX = DPI / 72  # pixels per point


def drawn(fig):
    """Draw fig and return its renderer."""
    fig.canvas.draw()
    return fig.canvas.get_renderer()


def tick_ends(lt):
    segments = np.array(lt.ticks.get_segments())
    return segments[:, 0], segments[:, 1]


def display_points(line):
    return line.get_transform().transform(line.get_xydata())


def horizontal_line(lw=2, **kwargs):
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot([0, 1, 2, 3], [0, 0, 0, 0], lw=lw)
    ax.set_ylim(-1, 1)
    return fig, ax, line


# The geometry of the normals.


def test_bisector_at_a_corner():
    normals = _vertex_normals([[0, 0], [1, 0], [1, 1]])
    assert_allclose(normals[0], [0, 1])
    assert_allclose(normals[1], np.array([-1, 1]) / np.sqrt(2))
    assert_allclose(normals[2], [-1, 0])


def test_repeated_points_are_passed_over():
    normals = _vertex_normals([[0, 0], [1, 0], [1, 0], [2, 0]])
    assert_allclose(normals, [[0, 1]] * 4)


def test_gaps_in_the_line():
    xy = [[0, 0], [1, 0], [np.nan, np.nan], [2, 1], [2, 2], [np.nan, 0], [5, 5]]
    normals = _vertex_normals(xy)
    assert_allclose(normals[:2], [[0, 1], [0, 1]])
    assert np.isnan(normals[2]).all()
    assert_allclose(normals[3:5], [[-1, 0], [-1, 0]])
    assert np.isnan(normals[5:]).all()  # not finite, and isolated


def test_line_that_turns_back():
    normals = _vertex_normals([[0, 0], [1, 0], [0, 0]])
    assert_allclose(normals[1], [0, 1])


def test_too_few_points():
    assert np.isnan(_vertex_normals([[1, 1]])).all()
    assert _vertex_normals(np.empty((0, 2))).shape == (0, 2)


# Locating the positions.


def test_locate_indices():
    j, f = _locate([0, 2, -1], None, 4)
    assert list(j) == [0, 2, 3]
    assert (f == 0).all()
    with pytest.raises(IndexError):
        _locate([4], None, 4)
    with pytest.raises(TypeError):
        _locate([0.5], None, 4)


def test_locate_values_of_param():
    j, f = _locate([0.5, 3, 6, 4.5, 0], [0, 1, 3, 6], 4)
    assert list(j) == [0, 2, 3, 2, 0]
    assert_allclose(f, [0.5, 0, 0, 0.5, 0])


def test_locate_decreasing_param():
    j, f = _locate([5.5, 3], [6, 3, 1, 0], 4)
    assert list(j) == [0, 1]
    assert_allclose(f, [0.5 / 3, 0])


def test_locate_rejects_bad_param():
    with pytest.raises(ValueError, match="strictly"):
        _locate([1], [0, 1, 1, 2], 4)
    with pytest.raises(ValueError, match="outside"):
        _locate([2.5], [0, 1, 2], 3)
    with pytest.raises(ValueError, match="points"):
        _locate([1], [0, 1, 2], 4)


def test_locate_snaps_to_data_points():
    j, f = _locate([1 + 1e-12, 2 - 1e-12], [0, 1, 2], 3)
    assert list(j) == [1, 2]
    assert (f == 0).all()


# Ticks as drawn.


def test_ticks_start_at_the_edge_of_the_line():
    fig, ax, line = horizontal_line(lw=2)
    lt = LineTicks(line, [0, 1, 2, 3], length=10)
    drawn(fig)
    start, end = tick_ends(lt)
    points = display_points(line)
    assert_allclose(start, points + [0, 1 * PX])
    assert_allclose(end, points + [0, 11 * PX])


@pytest.mark.parametrize("side, start, end", [("right", -1, -11), ("both", -11, 11)])
def test_sides(side, start, end):
    fig, ax, line = horizontal_line(lw=2)
    lt = LineTicks(line, [1, 2], length=10, side=side)
    drawn(fig)
    s, e = tick_ends(lt)
    points = display_points(line)[1:3]
    assert_allclose(s, points + [0, start * PX])
    assert_allclose(e, points + [0, end * PX])


def test_perpendicular_as_drawn():
    # A line at 45 degrees in data coordinates is steeper on the screen.
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot([0, 0.5, 1], [0, 5, 10])
    ax.set(xlim=(0, 1), ylim=(0, 10))
    lt = LineTicks(line, [1])
    drawn(fig)
    start, end = tick_ends(lt)
    tangent = np.diff(display_points(line), axis=0)[0]
    assert abs(np.dot(end[0] - start[0], tangent)) < 1e-9
    assert_allclose(np.hypot(*(end[0] - start[0])), 3.5 * PX)


def test_logarithmic_axes():
    fig, ax = plt.subplots(dpi=DPI)
    x = np.logspace(0, 3, 50)
    (line,) = ax.loglog(x, x**2)
    lt = LineTicks(line, [10, 30])
    drawn(fig)
    start, end = tick_ends(lt)
    tangent = np.diff(display_points(line), axis=0)[10]
    assert abs(np.dot(end[0] - start[0], tangent / np.hypot(*tangent))) < 1e-9


def test_interpolated_positions():
    fig, ax = plt.subplots(dpi=DPI)
    t = np.array([0.0, 1.0, 2.0])
    (line,) = ax.plot([0, 2, 2], [0, 0, 2], lw=0)
    ax.set(xlim=(-1, 3), ylim=(-1, 3), aspect="equal")
    lt = LineTicks(line, [0.25, 1, 1.5], param=t, length=10)
    drawn(fig)
    start, end = tick_ends(lt)
    expected = ax.transData.transform([[0.5, 0], [2, 0], [2, 1]])
    assert_allclose(start, expected)
    # Between data points, the ticks are perpendicular to the segment.
    a = 10 * PX / 2**0.5
    assert_allclose(end - start, [[0, 10 * PX], [-a, a], [-10 * PX, 0]])


def test_param_must_match_the_line():
    fig, ax, line = horizontal_line()
    with pytest.raises(ValueError, match="4 points"):
        LineTicks(line, [1], param=[0, 1, 2])


def test_the_line_changes():
    fig, ax, line = horizontal_line()
    lt = LineTicks(line, [-1])
    drawn(fig)
    line.set_data([0, 1, 2], [0, 0.5, 0.5])
    drawn(fig)
    start, _ = tick_ends(lt)
    assert_allclose(start[0], display_points(line)[-1] + [0, 1 * PX])


def test_saved_at_another_resolution():
    # Everything scales with the resolution: ticks are in points.
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot(np.sin(np.linspace(0, 6, 40)))
    lt = LineTicks(line, range(0, 40, 5), labels="{}")
    drawn(fig)
    at_100 = np.array(lt.ticks.get_segments())
    fig.savefig(io.BytesIO(), dpi=2 * DPI)
    assert_allclose(np.array(lt.ticks.get_segments()), 2 * at_100)


def test_constrained_layout():
    fig, ax = plt.subplots(dpi=DPI, layout="constrained")
    (line,) = ax.plot([0, 1, 2], [0, 0, 0], lw=0)
    lt = LineTicks(line, [0, 1, 2], labels=["a", "b", "c"])
    drawn(fig)
    start, _ = tick_ends(lt)
    assert_allclose(start, display_points(line))


def test_limits_change_and_autoscaling_still_works():
    fig, ax = plt.subplots()
    (line,) = ax.plot(np.arange(11), np.arange(11) ** 2)
    LineTicks(line, [5])
    drawn(fig)
    assert ax.get_xlim()[1] >= 10 and ax.get_ylim()[1] >= 100
    ax.set_xlim(2, 4)
    fig.set_size_inches(3, 2)
    drawn(fig)


def test_removal():
    fig, ax, line = horizontal_line()
    lt = LineTicks(line, [1])
    assert lt in ax.get_children()
    lt.remove()
    assert lt not in ax.get_children()
    drawn(fig)


@pytest.mark.parametrize("fmt", ["png", "pdf", "svg"])
def test_formats(fmt):
    fig, ax, line = horizontal_line()
    LineTicks(line, [0, 1, 2, 3], labels="{}")
    fig.savefig(io.BytesIO(), format=fmt)


# Styles.


def test_default_style():
    fig, ax, line = horizontal_line()
    line.set_color("tab:red")
    lt = LineTicks(line, [1])
    assert_allclose(lt.ticks.get_color()[0], [0.839, 0.153, 0.157, 1], atol=1e-3)
    assert lt.get_zorder() == line.get_zorder()


def test_aliases():
    fig, ax, line = horizontal_line()
    lt = LineTicks(line, [1], c="k", lw=3)
    assert_allclose(lt.ticks.get_color()[0], [0, 0, 0, 1])
    assert lt.ticks.get_linewidth()[0] == 3


# Labels.


def test_label_strings():
    fig, ax, line = horizontal_line()
    lt = LineTicks(line, [0.5, 1.5], param=[0, 1, 2, 3], labels="{:g} s")
    assert [t.get_text() for t in lt.texts] == ["0.5 s", "1.5 s"]
    lt = LineTicks(line, [0, 2], labels=lambda i: f"P{i}")
    assert [t.get_text() for t in lt.texts] == ["P0", "P2"]
    lt = LineTicks(line, [0, 2], labels=["A", "B"])
    assert [t.get_text() for t in lt.texts] == ["A", "B"]
    with pytest.raises(ValueError, match="2 labels"):
        LineTicks(line, [0, 1, 2], labels=["A", "B"])


@pytest.mark.parametrize("rotation", ["horizontal", "tick", "line"])
@pytest.mark.parametrize("side", ["left", "right"])
def test_label_gap(rotation, side):
    fig, ax, line = horizontal_line(lw=2)
    lt = LineTicks(
        line, [1], labels=["label"], length=5, pad=4, side=side, label_rotation=rotation
    )
    renderer = drawn(fig)
    _, end = tick_ends(lt)
    box = lt.texts[0].get_window_extent(renderer)
    gap = box.y0 - end[0, 1] if side == "left" else end[0, 1] - box.y1
    assert_allclose(gap, 4 * PX, atol=1e-6)
    assert_allclose((box.x0 + box.x1) / 2, end[0, 0], atol=1e-6)
    expected = {"horizontal": 0, "tick": 90, "line": 0}[rotation]
    assert lt.texts[0].get_rotation() % 180 == expected


def test_label_gap_at_an_angle():
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot([0, 1], [0, 1], lw=0)
    ax.set(xlim=(-1, 2), ylim=(-1, 2), aspect="equal")
    lt = LineTicks(line, [0], labels=["label"], length=5, pad=4)
    renderer = drawn(fig)
    _, end = tick_ends(lt)
    box = lt.texts[0].get_window_extent(renderer)
    # The tick points up and to the left: the point the gap beyond its end,
    # along the tick, is on the right or the bottom edge of the label's box.
    n = np.array([-1, 1]) / np.sqrt(2)
    q = end[0] + 4 * PX * n
    eps = 1e-6
    on_right = abs(q[0] - box.x1) < eps and box.y0 - eps <= q[1] <= box.y1 + eps
    on_bottom = abs(q[1] - box.y0) < eps and box.x0 - eps <= q[0] <= box.x1 + eps
    assert on_right or on_bottom
    assert not box.contains(*end[0])


def test_no_label_for_a_tick_out_of_view():
    fig, ax, line = horizontal_line()
    lt = LineTicks(line, [0, 1, 2, 3], labels="{}")
    ax.set_xlim(0.5, 2.5)
    renderer = drawn(fig)
    _, shown = lt._layout(renderer)
    assert [t.get_text() for t in shown] == ["1", "2"]


def test_labels_are_in_the_layout():
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot([0, 1, 2], [0, 1, 0])
    ax.set_ylim(0, 1)
    lt = LineTicks(line, [1], labels=["the top"], length=10)
    renderer = drawn(fig)
    label = lt.texts[0].get_window_extent(renderer)
    assert label.y0 > ax.bbox.y1  # above the axes
    tight = ax.get_tightbbox(renderer)
    assert tight.y1 >= label.y1 - 1e-6


def test_layout_before_the_first_draw():
    # With the axes off, nothing else brings the autoscaled limits up to date
    # before the layout engine asks for the labels' extent.
    fig, ax = plt.subplots(dpi=DPI, layout="constrained")
    (line,) = ax.plot([0, 10, 20], [0, 10, 0])
    ax.set_axis_off()
    lt = LineTicks(line, [1], labels=["the top"], length=10)
    renderer = fig.canvas.get_renderer()
    box = lt.get_tightbbox(renderer)
    assert fig.bbox.contains(box.x0, box.y0)
    drawn(fig)
    assert fig.bbox.contains(*lt.texts[0].get_window_extent(renderer).p1)


def test_ticks_out_of_view_are_not_in_the_layout():
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot(np.arange(100), np.arange(100))
    LineTicks(line, range(100), length=10)
    ax.set_xlim(40, 60)
    renderer = drawn(fig)
    assert ax.get_tightbbox(renderer).width < fig.bbox.width


def test_clipped_labels_are_not_in_the_layout():
    fig, ax = plt.subplots(dpi=DPI)
    (line,) = ax.plot([0, 1, 2], [0, 1, 0])
    ax.set_ylim(0, 1)
    lt = LineTicks(line, [1], labels=["the top"], length=10)
    lt.set_clip_on(True)
    renderer = drawn(fig)
    assert lt.texts[0].get_clip_on()
    label = lt.texts[0].get_window_extent(renderer)
    assert ax.get_tightbbox(renderer).y1 < label.y1


# Errors.


def test_errors():
    fig, ax, line = horizontal_line()
    with pytest.raises(TypeError, match="Line2D"):
        LineTicks(ax, [0])
    with pytest.raises(ValueError, match="plot it first"):
        LineTicks(Line2D([0, 1], [0, 1]), [0])
    with pytest.raises(ValueError, match="side"):
        LineTicks(line, [0], side="up")
    with pytest.raises(ValueError, match="label_rotation"):
        LineTicks(line, [0], label_rotation="vertical")
