import json,re
from pyproj import Geod
from shapely.geometry import LineString
from shapely.ops import linemerge
g=Geod(ellps="WGS84")
def parts(x): return [] if not x else [x["coordinates"]] if x["type"]=="LineString" else x["coordinates"]
def L(c): return g.line_length([q[0] for q in c],[q[1] for q in c])/1609.344
def show(fs,m=3):
    P=[c for f in fs for c in parts(f["geometry"])]
    if not P: return "none"
    k=linemerge([LineString([q[:2] for q in c]) for c in P if len(c)>1]); ks=[list(q.coords) for q in getattr(k,"geoms",[k])]
    return f"{len(fs)}f {sum(map(L,P)):.1f}mi; "+"; ".join("%.0f:%.2f,%.2f>%.2f,%.2f"%(L(c),*c[0],*c[-1]) for c in sorted(ks,key=L,reverse=True)[:7] if L(c)>m)
C={c["slug"]:c for c in json.load(open("<repo>/batches/united-states-oil/staging/discovery-crude-20261222/staged_new.json"))["candidates"]}
F=lambda n:json.load(open(n))["features"]
