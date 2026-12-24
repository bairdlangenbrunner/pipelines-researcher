from nl import *
from pyproj import Geod
feat=lambda p,c:{"type":"Feature","properties":p,"geometry":{"type":"LineString","coordinates":c}}
osmf=[feat({"osm_way":e["id"],**e.get("tags",{})},[[q["lon"],q["lat"]] for q in e["geometry"]]) for e in json.load(open("osm.json")) if e.get("geometry") and len(e["geometry"])>1]
def O(op=".",nm=".",ids=None): return [f for f in osmf if (f["properties"]["osm_way"] in ids if ids else re.search(op,s(f,"operator")) and re.search(nm,s(f,"name")))]
def ls(fs,m=1):
    for f in sorted(fs,key=lambda f:-L(f["geometry"]["coordinates"])):
        c=f["geometry"]["coordinates"]; p=f["properties"]
        if L(c)>m: print("  %d %5.1f %.2f,%.2f>%.2f,%.2f %s|%s|%s|%s|%s"%(p["osm_way"],L(c),*c[0],*c[-1],p.get("operator","")[:22],p.get("name","")[:50],p.get("substance",""),p.get("diameter",""),p.get("pipeline","")or p.get("man_made","")))
bb=lambda b:[f for f in osmf if any(b[0]<=q[0]<=b[2] and b[1]<=q[1]<=b[3] for q in f["geometry"]["coordinates"])]
