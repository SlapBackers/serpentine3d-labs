"""blendtangent loads into Serpentine3D: Move on a blend's second point shows
the tangent line in every pane, and the cursor snaps onto it near it.

The window is opened first and the plugin loaded into it after, the order
the app uses. 0.2.0 was only tested the other way round, where a patch of
the window class works; in the app the window had already registered the
method it patched, so the line never appeared."""

import numpy as np
import pytest


@pytest.fixture
def window(loaded):
    from PySide6.QtWidgets import QApplication
    from serpentine3d.app import MainWindow
    from serpentine3d.core import geometry as g
    QApplication.instance() or QApplication([])
    w = MainWindow()
    import sys
    from serpentine3d.plugins import PluginContext
    sys.modules["serpentine3d_plugin_blendtangent"].serpentine3d_plugin(
        PluginContext(w))
    a = g.make_line((0.0, 0.0, 0.0), (10.0, 0.0, 0.0))
    b = g.make_line((20.0, 10.0, 0.0), (30.0, 10.0, 0.0))
    w.scene.add(a)
    w.scene.add(b)
    blend = w.scene.add(g.blend_curves(a, b, continuity="tangent"))
    yield w, blend
    if w.processor.busy:
        w.processor.cancel()
    w.mark_saved()          # or closing asks about saving and waits for ever
    w.close()


def _move_from(w, blend, index):
    w.selection.set_subobjects([(blend.id, "cv", index)])
    w.processor.run("move")
    w.processor.provide((3.0, 4.0, 0.0))


def test_move_shows_the_tangent_line_in_every_pane(window):
    w, blend = window
    _move_from(w, blend, 1)
    for vp in w.all_viewports():
        assert vp.point_guides, f"no line in {vp._view_name}"
        (base, along), = vp.point_guides
        assert np.allclose(base, (3.0, 4.0, 0.0))
        assert np.allclose(along, (1.0, 0.0, 0.0))


def test_the_cursor_snaps_onto_the_line_near_it(window):
    w, blend = window
    _move_from(w, blend, 1)
    vp = w.all_viewports()[0]
    vp.set_view("top")
    vp.resize(800, 600)
    vp.grid_snap = False
    vp.camera.target = np.array([10.0, 4.0, 0.0])
    vp.camera.distance = 60.0
    scr = vp.camera.project(np.array([[12.0, 4.0, 0.0]]), 800, 600)[0]
    near = vp.world_point_at(float(scr[0]) + 1.0, float(scr[1]) + 6.0)
    assert near is not None and abs(near[1] - 4.0) < 1e-6, "no snap"
    assert vp._active_snap is not None and vp._active_snap[1] == "tan", \
        "caught the line without marking it"
    far = vp.world_point_at(float(scr[0]), float(scr[1]) + 80.0)
    assert far is not None and abs(far[1] - 4.0) > 1.0, "it locked"
    assert vp._active_snap is None or vp._active_snap[1] != "tan"


def test_the_tangent_snap_has_a_glyph_of_its_own(window):
    from serpentine3d.ui import viewport
    at, right, up = np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    tan = viewport._snap_marker("tan", at, right, up, 1.0)
    near = viewport._snap_marker("near", at, right, up, 1.0)
    assert len(tan) > len(near), "it fell through to the Near slash"


def test_the_end_point_and_other_commands_get_no_line(window):
    w, blend = window
    _move_from(w, blend, 0)
    assert all(not vp.point_guides for vp in w.all_viewports())
    w.processor.cancel()
    w.processor.run("line")
    assert all(not vp.point_guides for vp in w.all_viewports())


def test_moving_along_the_line_keeps_the_blend_tangent(window):
    from serpentine3d.core import geometry as g
    w, blend = window
    _move_from(w, blend, 1)
    w.processor.provide((9.0, 4.0, 0.0))
    assert not w.processor.busy
    pts = np.asarray(g.get_control_points(w.scene.get(blend.id).shape))
    assert abs(pts[1][1]) < 1e-9 and pts[1][0] > 10.0
