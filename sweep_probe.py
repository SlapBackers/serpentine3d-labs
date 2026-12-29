"""Compare OCCT's guided pipe shell with the exact sweep, worked out here.

Curvilinear guide, no contact: at each spine point the frame is built from
the direction to the guide point the same share of arc length along, and the
profile is carried rigidly by that frame.
"""
from importlib.metadata import version
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepGProp import BRepGProp
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt, gp_Vec
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
try:
    from OCP.collections import HArray1_gp_Pnt as Points
except ImportError:
    from OCP.TColgp import TColgp_HArray1OfPnt as Points

def curve(coords):
    pts = Points(1, len(coords))
    for i, c in enumerate(coords, 1):
        pts.SetValue(i, gp_Pnt(*map(float, c)))
    it = GeomAPI_Interpolate(pts, False, 1e-5); it.Perform()
    return it.Curve()

def wire(c):
    return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire()

def at(c, ts):
    return np.array([[p.X(), p.Y(), p.Z()] for p in (c.Value(float(t)) for t in ts)])

def d1(c, ts):
    out = []
    for t in ts:
        p, v = gp_Pnt(), gp_Vec(); c.D1(float(t), p, v); out.append((v.X(), v.Y(), v.Z()))
    return np.array(out)

def arc(c, n=20001):
    ts = np.linspace(c.FirstParameter(), c.LastParameter(), n)
    sp = np.linalg.norm(d1(c, ts), axis=1)
    s = np.concatenate(([0], np.cumsum((sp[1:] + sp[:-1]) / 2 * np.diff(ts))))
    return ts, s / s[-1]

def frames(spine, guide, ts):
    st, ss = arc(spine); gt, gs = arc(guide)
    tg = np.interp(np.interp(ts, st, ss), gs, gt)
    P, G, T = at(spine, ts), at(guide, tg), d1(spine, ts)
    N = G - P; N /= np.linalg.norm(N, axis=1, keepdims=True)
    B = np.cross(T, N); B /= np.linalg.norm(B, axis=1, keepdims=True)
    return P, G, np.stack([N, B, np.cross(N, B)], axis=2)

def area(grid):
    a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    return (np.linalg.norm(np.cross(b - a, c - a), axis=2).sum() + np.linalg.norm(np.cross(c - a, d - a), axis=2).sum()) / 2

CASES = {
 "trough (#272)": ([(0,0,0),(16,1,3),(34,0,0)], [(2,36,4),(14,34,11),(26,27,6)], [(0,0,0),(-3,18,-9),(2,36,4)]),
 "parallel rails": ([(0,0,0),(20,0,0),(40,0,0)], [(0,10,0),(20,10,0),(40,10,0)], [(0,0,0),(0,5,3),(0,10,0)]),
 "gentle bend":   ([(0,0,0),(20,3,0),(40,0,0)], [(0,10,0),(20,14,2),(40,10,0)], [(0,0,0),(0,5,3),(0,10,0)]),
}
def main():
    print("cadquery-ocp", version("cadquery-ocp"))
    for name, (r, gd, pr) in CASES.items():
        spine, guide, prof = curve(r), curve(gd), curve(pr)
        for label, setup in (("default", lambda s: None), ("ForceApproxC1", lambda s: s.SetForceApproxC1(True)),
                             ("tol 1e-6", lambda s: s.SetTolerance(1e-6, 1e-6, 1e-6))):
            sw = BRepOffsetAPI_MakePipeShell(wire(spine)); sw.SetMode(wire(guide), True); setup(sw); sw.Add(wire(prof)); sw.Build()
            if not sw.IsDone():
                print(name, label, "FAILED"); continue
            ex = TopExp_Explorer(sw.Shape(), TopAbs_ShapeEnum.TopAbs_FACE)
            f = (TopoDS.Face_s if hasattr(TopoDS, "Face_s") else TopoDS.Face)(ex.Current())
            S = BRepAdaptor_Surface(f)
            n = 161
            ts = np.linspace(spine.FirstParameter(), spine.LastParameter(), n)
            us = np.linspace(prof.FirstParameter(), prof.LastParameter(), n)
            P, G, F = frames(spine, guide, ts)
            local = (at(prof, us) - P[0]) @ F[0]
            exact = P[:, None, :] + np.einsum("tij,uj->tui", F, local)
            su = np.linspace(S.FirstUParameter(), S.LastUParameter(), n)
            sv = np.linspace(S.FirstVParameter(), S.LastVParameter(), n)
            got = np.array([[(lambda p: (p.X(), p.Y(), p.Z()))(S.Value(float(u), float(v))) for u in su] for v in sv])
            err = np.linalg.norm(got - exact, axis=2)
            gp = GProp_GProps(); BRepGProp.SurfaceProperties_s(sw.Shape(), gp, 1e-8)
            try: knots = f"deg {S.VDegree()} knots {S.NbVKnots()}"
            except Exception: knots = "plain surface"
            far = np.linalg.norm(exact[:, -1] - G, axis=1).max()
            print(f"{name:16s} {label:14s} area {gp.Mass():10.4f} exact {area(exact):10.4f}  max off {err.max():.2e} mean {err.mean():.2e}  {knots}  err reported {sw.ErrorOnSurface():.2e}  (exact sweep's far edge to rail 2: {far:.3f})")

if __name__ == "__main__":
    main()
