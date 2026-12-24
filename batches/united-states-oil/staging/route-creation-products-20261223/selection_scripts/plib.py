import sys,json,re,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/../gis")
import xml.etree.ElementTree as ET
from look import L,parts,show,g,LineString,linemerge
H=os.path.dirname(os.path.abspath(__file__))+"/"
F=lambda n:json.load(open(H+n))["features"]
rrc=F("rrc_prod.geojson"); eia=F("eia.geojson"); p66=F("st_p66pub_0.geojson"); mid=F("st_p66_1.geojson"); mi=F("st_mi_5.geojson"); ind=F("../gis/ind.geojson"); OS=json.load(open(H+"osm.json"))
def feat(p,c): return {"type":"Feature","properties":p,"geometry":{"type":"LineString","coordinates":c}}
osmf=[feat({"osm_way":e["id"],**e.get("tags",{})},[[q["lon"],q["lat"]] for q in e["geometry"]]) for e in OS if e.get("geometry") and len(e["geometry"])>1]
s=lambda f,k:str(f["properties"].get(k) or "")
def T(op,sy=".",su=".",dia=None,st="In"): return [f for f in rrc if f["geometry"] and re.search(op,s(f,"OPERATOR")) and re.search(sy,s(f,"SYSTEM_NAME")) and re.search(su,s(f,"SUBSYSTEM_NAME")) and (dia is None or f["properties"]["DIAMETER"] in dia) and s(f,"STATUS").startswith(st)]
def E(*ids): return [f for f in eia if f["properties"].get("FID",f.get("id")) in ids]
def PH(rx): return [f for f in p66 if f["geometry"] and re.search(rx,s(f,"LINE_DESCRIPTION"))]
def O(op=".",nm=".",ids=None): return [f for f in osmf if (f["properties"]["osm_way"] in ids if ids else re.search(op,s(f,"operator")) and re.search(nm,s(f,"name")))]
def K(fn,nm="."):
    n="{http://www.opengis.net/kml/2.2}"; out=[]
    for p in ET.parse(H+"../kml/"+fn+".kml").getroot().iter(n+"Placemark"):
        t=(p.findtext(n+"name") or "").strip()
        if re.search(nm,t):
            for ls in p.iter(n+"LineString"):
                c=[[float(v) for v in q.split(",")[:2]] for q in ls.findtext(n+"coordinates").split()]
                if len(c)>1: out.append(feat({"name":t},c))
    return out
def I(co,sz=None,ty="Refined"): return [f for f in ind if f["geometry"] and re.search(co,s(f,"CO_NAME")) and re.search(ty,s(f,"PIPE_TYPE")) and (sz is None or re.fullmatch(sz,s(f,"PIPE_SIZE").strip()))]
def M(o): return [f for f in mi if s(f,"OpShortNm")==o]
def dens(fs): 
    n=sum(len(c) for f in fs for c in parts(f["geometry"])); l=sum(L(c) for f in fs for c in parts(f["geometry"])); return n/max(l,.1)
def box(fs,x0,x1,y0,y1): return [f for f in fs if f["geometry"] and all(x0<=q[0]<=x1 and y0<=q[1]<=y1 for c in parts(f["geometry"]) for q in c)]
def hit(fs,x,y,d=.15): return [f for f in fs if f["geometry"] and any(abs(q[0]-x)<d and abs(q[1]-y)<d for c in parts(f["geometry"]) for q in c)]
