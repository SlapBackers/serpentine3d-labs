"""Is OCCT's second derivative of the guided frame wrong by exactly one term?"""
from importlib.metadata import version
import numpy as np
from OCP.GeomFill import GeomFill_GuideTrihedronAC
from OCP.GeomAdaptor import GeomAdaptor_Curve
from OCP.gp import gp_Vec
from sweep_probe import curve, CASES
v = lambda x: np.array([x.X(), x.Y(), x.Z()])
print("cadquery-ocp", version("cadquery-ocp"))
for name, (r, gd, _) in CASES.items():
    spine, guide = curve(r), curve(gd)
    law = GeomFill_GuideTrihedronAC(GeomAdaptor_Curve(guide)); law.SetCurve(GeomAdaptor_Curve(spine))
    a, b = spine.FirstParameter(), spine.LastParameter(); law.SetInterval(a, b)
    def D1(t):
        w = [gp_Vec() for _ in range(6)]; law.D1(float(t), *w); return [v(x) for x in w]
    worst = worst_fixed = 0; flags = set()
    for t in np.linspace(a, b, 11)[1:-1]:
        w = [gp_Vec() for _ in range(9)]; flags.add(law.D2(float(t), *w))
        T, dT, d2T, N, dN, d2N, B, dB, d2B = [v(x) for x in w]
        h = 1e-5 * (b - a); hi, lo = D1(t + h), D1(t - h)
        true = (hi[5] - lo[5]) / (2 * h)
        p, To, DTo = None, gp_Vec(), gp_Vec()
        from OCP.gp import gp_Pnt
        spine.D2(float(t), gp_Pnt(), To, DTo); To, DTo = v(To), v(DTo)
        dtn = (np.cross(DTo, N) + np.cross(To, dN)) / np.linalg.norm(np.cross(To, N))
        fixed = d2B + (1 - dtn @ dtn) * B          # put |DTN|^2 where 1 was
        worst = max(worst, np.abs(d2B - true).max()); worst_fixed = max(worst_fixed, np.abs(fixed - true).max())
    print(f"{name:16s} D2 returns {flags}  worst error in D2BiNormal {worst:.3e}, with the one term corrected {worst_fixed:.3e}")
