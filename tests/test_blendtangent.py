"""blendtangent loads into Serpentine3D: a blend's second point, dragged in a
viewport, slides only along the tangent line of the curve it starts from."""

import numpy as np
import pytest


@pytest.fixture
def pane(loaded):
    from PySide6.QtWidgets import QApplication
    from serpentine3d.core import geometry as g
    from serpentine3d.core.scene import Scene
    from serpentine3d.core.selection import SelectionManager
    from serpentine3d.ui.viewport import Viewport
    QApplication.instance() or QApplication([])
    scene = Scene()
    vp = Viewport(scene, SelectionManager(scene))
    vp.resize(800, 600)
    vp.set_view("top")
    vp.grid_snap = False
    a = g.make_line((0.0, 0.0, 0.0), (10.0, 0.0, 0.0))
    b = g.make_line((20.0, 10.0, 0.0), (30.0, 10.0, 0.0))
    scene.add(a)
    scene.add(b)
    obj = scene.add(g.blend_curves(a, b, continuity="tangent"))
    vp.camera.target = np.array([15.0, 5.0, 0.0])
    vp.camera.distance = 60.0
    vp.cv_enabled.add(obj.id)
    return vp, obj


def _points(vp, obj):
    from serpentine3d.core import geometry as g
    return np.asarray(g.get_control_points(vp.scene.get(obj.id).shape),
                      float)


def _mouse(vp, kind, x, y):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    kinds = {
        "press": (QEvent.Type.MouseButtonPress, left, left,
                  vp.mousePressEvent),
        "move": (QEvent.Type.MouseMove, none, left, vp.mouseMoveEvent),
        "release": (QEvent.Type.MouseButtonRelease, left, none,
                    vp.mouseReleaseEvent),
    }
    t, button, buttons, handler = kinds[kind]
    handler(QMouseEvent(t, QPointF(x, y), QPointF(x, y), button, buttons,
                        Qt.KeyboardModifier.NoModifier))


def test_the_second_point_slides_on_the_tangent_line(pane):
    vp, obj = pane
    before = _points(vp, obj)
    scr = vp.camera.project(before[1:2], vp.width(), vp.height())
    x, y = float(scr[0][0]), float(scr[0][1])
    _mouse(vp, "press", x, y)
    assert vp._labs_guide is not None, "the point did not get its line"
    _mouse(vp, "move", x + 40.0, y - 60.0)
    _mouse(vp, "release", x + 40.0, y - 60.0)
    after = _points(vp, obj)
    assert after[1][0] > before[1][0] + 1.0, "the point did not slide"
    assert abs(after[1][1]) < 1e-6, "the point left the tangent line"
    assert np.allclose(after[0], before[0])


def test_a_curve_touching_nothing_drags_anywhere(pane):
    vp, obj = pane
    for o in list(vp.scene.all()):
        if o.id != obj.id:
            vp.scene.remove(o.id)
    before = _points(vp, obj)
    scr = vp.camera.project(before[1:2], vp.width(), vp.height())
    x, y = float(scr[0][0]), float(scr[0][1])
    _mouse(vp, "press", x, y)
    assert vp._labs_guide is None
    _mouse(vp, "move", x, y - 40.0)
    _mouse(vp, "release", x, y - 40.0)
    assert _points(vp, obj)[1][1] > before[1][1] + 1.0


def test_the_lines_are_drawn_without_error(pane):
    vp, obj = pane
    assert set(vp._cv_guides(vp.scene.get(obj.id))) == {1, 2}
