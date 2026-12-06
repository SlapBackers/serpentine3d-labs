import sys

import numpy as np

# The names the functions below use in Serpentine3D's own modules.
from serpentine3d.core import occ
from serpentine3d.core.geometry import (GeometryError, _control_point_map,
                                        edges_of, gp_Pnt, gp_Vec, tol)
from serpentine3d.utils.math3d import ray_line_parameter

# The colour of the line, theme.TANGENT_GUIDE on the branch.
TANGENT_GUIDE = (0.36, 0.80, 1.0, 0.9)


# @extract serpentine3d/core/geometry.py::_curve_end_tangents

# @extract serpentine3d/core/geometry.py::tangent_guides

# @extract serpentine3d/ui/viewport.py::on_guide

# @extract serpentine3d/ui/viewport.py::guide_segments


def _cv_guides(self, obj) -> dict:
    """Viewport._cv_guides on the branch: a curve's guided points, worked
    out again only when the scene changes."""
    if obj is None or obj.kind != "curve":
        return {}
    cache = self.__dict__.setdefault("_guide_cache", {})
    rev = getattr(self.scene, "revision", None)
    hit = cache.get(obj.id)
    if hit is not None and hit[0] == rev and hit[1] is obj.shape:
        return hit[2]
    others = [o.shape for o in self.scene.visible_objects()
              if o.kind == "curve" and o.id != obj.id]
    try:
        guides = tangent_guides(obj.shape, others)
    except Exception:                                       # noqa: BLE001
        guides = {}
    cache[obj.id] = (rev, obj.shape, guides)
    return guides


def _hook_into_the_app():
    """What the pull request changes in the viewport, done from outside for
    this preview: the tangent lines are drawn with the control points, and a
    point that has a line is dragged along it instead of in the screen's
    plane."""
    from serpentine3d.core import geometry as g
    from serpentine3d.ui import viewport
    from OpenGL import GL

    V = viewport.Viewport
    if getattr(V, "_labs_blendtangent", False):
        return
    V._labs_blendtangent = True
    V._cv_guides = _cv_guides
    press, move, release = V.mousePressEvent, V.mouseMoveEvent, \
        V.mouseReleaseEvent
    draw = V._draw_control_points

    def mousePressEvent(self, ev):
        press(self, ev)
        self._labs_guide = None
        if self._cv_drag is not None:
            obj_id, index = self._cv_drag[0], self._cv_drag[1]
            self._labs_guide = self._cv_guides(
                self.scene.get(obj_id)).get(index)

    def mouseMoveEvent(self, ev):
        guide = getattr(self, "_labs_guide", None)
        if (guide is None or self._cv_drag is None
                or self.gumball.drag is not None
                or ev.buttons() & self._nav_button()):
            return move(self, ev)
        pos = ev.position()
        obj_id, index = self._cv_drag[0], self._cv_drag[1]
        origin, direction = self.camera.ray_through(
            pos.x(), pos.y(), self.width(), self.height())
        hit = on_guide(origin, direction, *guide)
        obj = self.scene.get(obj_id)
        if hit is not None and obj is not None:
            try:
                self.scene.replace_shape(
                    obj_id, g.move_control_point(obj.shape, index,
                                                 tuple(hit)))
            except g.GeometryError:
                pass
        self._last_mouse = pos

    def mouseReleaseEvent(self, ev):
        self._labs_guide = None
        return release(self, ev)

    def _draw_control_points(self, mvp):
        draw(self, mvp)
        if not self.cv_enabled:
            return
        GL.glDisable(GL.GL_DEPTH_TEST)
        try:
            for obj_id in list(self.cv_enabled):
                obj = self.scene.get(obj_id)
                if obj is None or obj.kind != "curve":
                    continue
                pts, grid = self._cv_entry(obj)
                if pts is None or grid is not None:
                    continue
                lines = guide_segments(pts, self._cv_guides(obj))
                if len(lines):
                    self._preview.update(
                        viewport.rebased(lines, self._frame_anchor))
                    self._draw_lines(self._preview, mvp, TANGENT_GUIDE, 1.5)
        finally:
            GL.glEnable(GL.GL_DEPTH_TEST)

    V.mousePressEvent = mousePressEvent
    V.mouseMoveEvent = mouseMoveEvent
    V.mouseReleaseEvent = mouseReleaseEvent
    V._draw_control_points = _draw_control_points


def serpentine3d_plugin(ctx):
    try:
        _hook_into_the_app()
    except Exception as exc:                                # noqa: BLE001
        print(f"blendtangent: unavailable ({exc})", file=sys.stderr)
