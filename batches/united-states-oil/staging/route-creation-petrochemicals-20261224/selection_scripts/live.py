import json,subprocess,urllib.parse,collections
B="https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13/query?"
def q(where,geom=False):
    p={"where":where,"outFields":"*","returnGeometry":"true" if geom else "false","f":"geojson","outSR":"4326"}
    out=[];o=0
    while 1:
        d=json.loads(subprocess.run(["curl","-s","--max-time","90","-A","Mozilla/5.0",B+urllib.parse.urlencode({**p,"resultOffset":o})],capture_output=True,text=True).stdout)
        if "features" not in d: print(where,str(d)[:300]);return out
        out+=d["features"]
        if len(d["features"])<1000: return out
        o+=1000
def tab(fs,mn=1):
    g=collections.defaultdict(lambda:[0,set()])
    for f in fs:
        p={k.split(".")[-1]:v for k,v in f["properties"].items()}
        k=tuple(str(p.get(x)) for x in("T4PERMIT","OPERATOR","SYSTEM_NAME","SUBSYSTEM_NAME","STATUS","DIAMETER","COMMODITY"))
        mk=next(x for x in p if "MILES" in x.upper() and "PERMIT" not in x.upper()) if any("MILES" in x.upper() and "PERMIT" not in x.upper() for x in p) else None
        g[k][0]+=float(p.get(mk) or 0) if mk else 0; g[k][1].add(p.get("COUNTY_NAME"))
    for k,v in sorted(g.items(),key=lambda x:-x[1][0]):
        if v[0]>=mn: print(round(v[0],1),k,sorted(map(str,v[1])))
