import math
import sys

import numpy as np

# The names the functions below use in Serpentine3D's own modules.
from serpentine3d.core import occ
from serpentine3d.core.geometry import (GeometryError, _control_point_map,
                                        edges_of, gp_Pnt, gp_Vec, tol)

# _tangent_lines calls g.tangent_guides, which the released app does not
# have: this plugin carries it, so `g` is the plugin.
g = sys.modules[__name__]

MOVE_TO = "Point to move to"


# @extract serpentine3d/core/geometry.py::_curve_end_tangents

# @extract serpentine3d/core/geometry.py::tangent_guides

# @extract serpentine3d/commands/transform.py::_tangent_lines

# The branch's snap glyphs, with the tangent one ("tan") added.
# @extract serpentine3d/ui/viewport.py::_snap_marker


def _on_point_guide(self, px, py, radius_px: float = 12.0):
    """Viewport._on_point_guide on the branch: the point of a guide line
    the cursor is within reach of, nearest first; a pull, not a lock."""
    from serpentine3d.utils.math3d import normalize, ray_line_parameter
    guides = getattr(self, "point_guides", None)
    if not guides:
        return None
    origin, direction = self.camera.ray_through(px, py, self.width(),
                                                self.height())
    best = None
    for base, axis in guides:
        base = np.asarray(base, float)
        unit = normalize(np.asarray(axis, float))
        t = ray_line_parameter(origin, direction, base, unit)
        if t is None:
            continue
        p = base + t * unit
        scr = self.camera.project(p[None, :], self.width(), self.height())[0]
        gap = math.hypot(float(scr[0]) - px, float(scr[1]) - py)
        if gap <= radius_px and (best is None or gap < best[0]):
            best = (gap, p)
    if best is None:
        return None
    return tuple(float(c) for c in best[1])


def _hook_into_the_app():
    """What the pull request changes in the viewport, done from outside for
    this preview: it draws the lines a prompt offers, and the cursor snaps
    onto one near it."""
    from serpentine3d.ui import theme, viewport

    V = viewport.Viewport
    if getattr(V, "_labs_blendtangent", False):
        return
    V._labs_blendtangent = True
    V.point_guides = None
    V._on_point_guide = _on_point_guide
    pick, preview = V.world_point_at, V._draw_preview

    def world_point_at(self, px, py):
        p = pick(self, px, py)
        if (self.point_guides and self.space == "model"
                and self._active_snap is None
                and self._locked_axis() is None and self.point_axis is None):
            on = self._on_point_guide(px, py)
            if on is not None:
                self._active_snap = (on, "tan")
                return on
        return p

    def _draw_preview(self, mvp):
        preview(self, mvp)
        if not (self.point_mode and self.space == "model"
                and self.point_guides):
            return
        from OpenGL import GL
        GL.glDisable(GL.GL_DEPTH_TEST)
        try:
            snap = self._active_snap
            on_line = snap is not None and snap[1] == "tan"
            for base, axis in self.point_guides:
                self._preview.update(viewport.rebased(
                    viewport._axis_guide(base, axis,
                                         self.camera.distance * 4.0),
                    self._frame_anchor))
                self._draw_lines(self._preview, mvp,
                                 (*theme.CONTROL_POINT,
                                  1.0 if on_line else 0.6),
                                 2.0 if on_line else 1.0)
        finally:
            GL.glEnable(GL.GL_DEPTH_TEST)

    V.world_point_at = world_point_at
    viewport._snap_marker = _snap_marker
    V._draw_preview = _draw_preview



def _watch(window):
    """Give Move's 'to' prompt the tangent lines of the held points, and
    hand them to every pane (the branch does this in cmd_move and
    MainWindow._sync_command_state).

    A listener of its own on the window's processor, not a patch of
    MainWindow._sync_command_state: the window has already registered that
    method by the time plugins load, so a patch of it is never called."""
    from serpentine3d.commands.base import PointReq
    if getattr(window, "_labs_blendtangent", False):
        return
    window._labs_blendtangent = True

    def offer_lines():
        req = window.processor.request
        guides = None
        if isinstance(req, PointReq):
            guides = getattr(req, "guides", None)
            active = getattr(window.processor, "active", None)
            if (guides is None and active is not None
                    and active.name == "move"
                    and req.prompt.startswith(MOVE_TO)
                    and req.rubber_from is not None):
                try:
                    guides = _tangent_lines(window.ctx,
                                            window.ctx.held_parts(),
                                            req.rubber_from)
                except Exception as exc:                    # noqa: BLE001
                    print(f"blendtangent: {exc}", file=sys.stderr)
                    guides = None
                req.guides = guides
        for vp in window.all_viewports():
            vp.point_guides = guides
            vp.update()

    window.processor.add_listener(offer_lines)


def serpentine3d_plugin(ctx):
    try:
        _hook_into_the_app()
        window = getattr(ctx, "window", None)
        if window is not None:
            _watch(window)
    except Exception as exc:                                # noqa: BLE001
        print(f"blendtangent: unavailable ({exc})", file=sys.stderr)
