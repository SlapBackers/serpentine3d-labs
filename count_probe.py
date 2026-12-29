from importlib.metadata import version
import OCP
from OCP.GCPnts import GCPnts_UniformAbscissa, GCPnts_QuasiUniformAbscissa
from OCP.GeomAdaptor import GeomAdaptor_Curve
from OCP.Geom import Geom_Line
from OCP.gp import gp_Pnt, gp_Dir
ad = GeomAdaptor_Curve(Geom_Line(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), 0.0, 20.0)
print("cadquery-ocp", version("cadquery-ocp"))
print("line of length 20; asked for 5 points ->", GCPnts_UniformAbscissa(ad, 5, 1e-6).NbPoints(), "; asked for every 5.0 units ->", GCPnts_UniformAbscissa(ad, 5.0, 1e-6).NbPoints())
print("keywords: NbPoints=5 ->", end=" ")
try: print(GCPnts_UniformAbscissa(ad, NbPoints=5, Toler=1e-6).NbPoints())
except Exception as e: print(type(e).__name__, str(e)[:900])
print(GCPnts_UniformAbscissa.__init__.__doc__[:2500])
