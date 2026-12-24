import sys,json,re,os
sys.path.insert(0,"../gis")
from look import L,parts,show,g,LineString,linemerge
F=lambda n:json.load(open(n))["features"]
rrc=[f for f in F("rrc_hvl.geojson") if f["geometry"]]
s=lambda f,k:str(f["properties"].get(k) or "")
def T(op=".",sy=".",su=".",dia=None,st="."): return [f for f in rrc if re.search(op,s(f,"OPERATOR")) and re.search(sy,s(f,"SYSTEM_NAME")) and re.search(su,s(f,"SUBSYSTEM_NAME")) and (dia is None or f["properties"]["DIAMETER"] in dia) and re.search(st,s(f,"STATUS"))]
import collections
def grp(fs,m=2,top=30):
    d=collections.defaultdict(list)
    for f in fs: d[(s(f,"OPERATOR")[:28],s(f,"SYSTEM_NAME"),s(f,"SUBSYSTEM_NAME"),f["properties"]["DIAMETER"],s(f,"STATUS")[:5])].append(f)
    for k,v in sorted(d.items(),key=lambda x:-sum(L(c) for f in x[1] for c in parts(f["geometry"])))[:top]: 
        if sum(L(c) for f in v for c in parts(f["geometry"]))>m: print("  ",k,show(v,3)[:170])
