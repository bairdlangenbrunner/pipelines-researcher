import sys,os,pathlib
sys.argv+=[""]
from trn import *
R="<repo>/batches/united-states-oil/staging/"
OUT=pathlib.Path(R+"route-creation-ngl-20261224/source_geometry"); OUT.mkdir(parents=True,exist_ok=True)
C={c["slug"]:c for c in json.load(open(R+"discovery-ngl-20261224/staged_new.json"))["candidates"] if c["class"]=="new_row"}
A="https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/"
RL="https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13"
FT="https://services.arcgis.com/jDGuO8tYggdCCnUJ/arcgis/rest/services/"
NOL="public map; no license stated"
SRC={"rrc":("Railroad Commission of Texas pipeline map, highly volatile liquid lines",RL,"Texas public record"),
"rp":("Railroad Commission of Texas public map viewer","https://www.rrc.texas.gov/resource-center/research/gis-viewer/",""),
"p66":("Phillips 66 public pipeline map",A+"publicpipeupdate/FeatureServer/0",NOL),
"mid":("Phillips 66 Midstream map",A+"Philips_66_Midstream_Map/FeatureServer/2",NOL),
"me":("FracTracker Alliance map of the Mariner East lines",FT+"Mariner_East_Technical_Deficiency/FeatureServer/9",NOL),
"mw":("FracTracker Alliance map of MarkWest lines in Ohio, Pennsylvania and West Virginia",FT+"MarkWest_Appalachia_OH,_PA,_and_WV_Pipeline_Proposals/FeatureServer/0",NOL),
"bg":("FracTracker Alliance map of the Bluegrass Pipeline proposal",FT+"Bluegrass_Pipeline_Proposal/FeatureServer/0",NOL),
"eia":("U.S. government hydrocarbon gas liquids pipeline map","https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Hydrocarbon_Gas_Liquids_Pipelines_1/FeatureServer/0","U.S. government public domain"),
"mon":("Williams map of the Monarch Pipeline","https://www.williams.com/wp-content/uploads/sites/14/2019/12/Monarch-Pipeline-map-A.pdf",NOL),
"gaz":("U.S. Census Bureau place points, 2024 gazetteer","https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip","U.S. government public domain")}
NOBET="No company, permit or state map of this line with usable geometry was found, so the federal map was used. It draws the whole line with only a handful of points, so it shows the general path and can be many miles off in places."
ml=lambda fs:sum(L(c) for f in fs for c in parts(f["geometry"]))
rows=[];done={}
def dump(short,fs,srcs,acc,what,sel,fit=(),opn=(),**x):
    slug=short if short in C else short+"-ngl-pipeline"
    if slug not in C: print("!! UNKNOWN",slug); return
    if not fs: print("!! EMPTY",slug); return
    SS=[SRC[z] if isinstance(z,str) else z for z in srcs]
    q={"source":SS[0][0],"layer":SS[0][1],"saved":"2026-12-24","accuracy":acc,"refs":list(dict.fromkeys(z[1] for z in SS)),"license":SS[0][2],"what":what,"selection":sel,"fit":list(fit),"open":list(opn),**x}
    json.dump({"type":"FeatureCollection","selection":q,"features":fs},open(OUT/(slug+".geojson"),"w"))
    v=C[slug]["values"]; w=float(v["LengthKnown"]) if v.get("LengthKnown") else 0; w*=1 if v.get("LengthKnownUnits")=="mi" else .6213712
    done[slug]=1; r=ml(fs)/w if w else 0; print(("** " if w and not .85<=r<=1.15 else "   ")+f"{short[:44]:44} {ml(fs):7.1f} / {w:7.1f} {r:4.2f} {acc[:8]} {srcs[0] if isinstance(srcs[0],str) else 'kml'}")
WH="This is a mapped route for the new row, taken from "
def tx(short,fs,acc="high",fit=(),opn=(),**x):
    k=sorted({(s(f,"OPERATOR"),s(f,"SYSTEM_NAME"),s(f,"SUBSYSTEM_NAME")) for f in fs})
    dump(short,fs,["rrc","rp"],acc,WH+"the Texas Railroad Commission's pipeline map.","Pieces used: "+"; ".join(f"operator {a}, system {b}, subsystem {c}" for a,b,c in k)+".",fit,opn,**x)
def osm(short,fs,acc="high",fit=(),opn=(),raw=None,extra="",**x):
    raw=raw or fs; lid=max(raw,key=lambda f:ml([f]))["properties"]["osm_way"]; ids=sorted({f["properties"]["osm_way"] for f in raw}); nm=sorted({s(f,"name") or "no name" for f in raw})
    dump(short,fs,[("OpenStreetMap, longest piece",f"https://www.openstreetmap.org/way/{lid}","Open Database License (ODbL), credit OpenStreetMap contributors")],acc,WH+"OpenStreetMap.",
      ("Way numbers used: "+", ".join(map(str,ids[:40]))+(f" and {len(ids)-40} more" if len(ids)>40 else "")+". ")+"Names on the map: "+", ".join(nm[:12])+". "+extra,fit,opn,odbl=True,**x)
def ph(short,fs,acc="high",fit=(),opn=()):
    dump(short,fs,["p66"],acc,WH+"the Phillips 66 public pipeline map.","Lines used: "+"; ".join(sorted({s(f,"LINE_DESCRIPTION") for f in fs}))+".",fit,opn)
def ei(short,fs,fids,extra="",fit=(),opn=(),**x):
    nm=sorted({s(f,"Pipename") for f in E(*fids)}); dump(short,fs,["eia"],"low","This is a simplified route for the new row, taken from a federal map.",f"Line used: {', '.join(nm)} (record {', '.join(map(str,fids))}). {extra}",[NOBET,*fit],opn,**x)
def km(short,fs,fn,extra="",fit=(),opn=(),acc="low"):
    dump(short,fs,[kml(fn)],acc,"This is a mapped route for the new row, taken from Sunoco's public pipeline page.","The map file is the one behind the page's map. "+extra,[GEN,*fit],opn)
def line(pts):
    out=[]
    for a,b in zip(pts,pts[1:]):
        n=max(1,int(D(a,b)//5)); seg=[a]+[list(q) for q in g.npts(*a,*b,n)]+[b]; out+=seg if not out else seg[1:]
    return feat({"note":"straight sketch line, not a mapped route"},out)
def sk(short,pts,names,fit=(),opn=(),src="gaz",**x):
    dump(short,[line(pts)],["gaz"]+([src] if src!="gaz" else []),"very low (straight line/schematic)","This is a straight sketch between known places for the new row. It is not a mapped route.","The line was drawn straight between these points: "+", ".join(names)+".",
     ["No company, state, federal or OpenStreetMap line that shows this pipeline was found.","A straight line is shorter than the real pipe, so the length should not be read as a measurement.",*fit],["Replace this when a real map turns up.",*opn],method="endpoints_greatcircle",route_notes="CB: route guessed from endpoints",**x)
def mixed(short,fs,srcs,sel,pts,names,fit=(),opn=(),**x):
    dump(short,fs+[line(pts)],srcs+["gaz"],"low","This is a partly mapped route for the new row. The rest is a straight sketch.",sel+" The last part was drawn straight between "+" and ".join(names)+".",fit,["The last part is only a straight sketch, so the whole route is rated low.",*opn],route_notes="CB: route from GIS source, last part guessed from endpoints",**x)
def den(fs):
    o=[]
    for f in fs:
        for c in parts(f["geometry"]):
            d=[]
            for a,b in zip(c,c[1:]):
                n=int(D(a[:2],b[:2])//.5); d+=[a[:2]]+([list(q) for q in g.npts(*a[:2],*b[:2],n)] if n else [])
            o.append(feat(f["properties"],d+[c[-1][:2]]))
    return o
end=lambda fs,p:min((q[:2] for f in fs for c in parts(f["geometry"]) for q in (c[0],c[-1])),key=lambda q:D(q,p))
