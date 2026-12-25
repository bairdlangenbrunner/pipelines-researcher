"""Save the state-map pieces for every vetted row that carries a map_where clause (the same clause its length is cited from)."""
from base import *
import base
from live import q
base.OUT=pathlib.Path(R+"route-creation-petrochemicals-20261224/source_geometry")
D=R+"discovery-petrochemicals-20261224/"
base.C=C={c["slug"]:c for c in json.load(open(D+"staged_new.json"))["candidates"] if c["class"]=="new_row"}
def uq(fs):
    seen=set();o=[]
    for f in fs:
        k=json.dumps(sorted((lambda c:min(c,c[::-1]))([[round(q[0],5),round(q[1],5)] for q in c]) for c in parts(f["geometry"])))
        if k not in seen: seen.add(k);o.append(f)
    return o
def thin(f):
    from shapely.geometry import shape,mapping
    f["geometry"]=json.loads(json.dumps(mapping(shape(f["geometry"]).simplify(0.00001)))); return f
for slug in C:
    d=json.load(open(D+"discovery/vetted/"+slug+".json"))
    if not d.get("map_where"): continue
    fs=[thin(f) for f in uq(q(d["map_where"],True)) if f.get("geometry")]
    if slug.startswith("clemens"): fs=[f for f in fs if max(c[0] for l in parts(f["geometry"]) for c in l)>-95.7]  # a stray 0.04-mile piece at Sweeny
    m=ml(fs); print(slug,len(fs),"pieces",round(m,1),"mi, stated",C[slug]["values"]["LengthKnown"])
    tx(slug,fs)
