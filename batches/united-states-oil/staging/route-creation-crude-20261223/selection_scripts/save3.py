import sys,io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from save2 import *
from shapely.geometry import mapping
VL="very low (straight line/schematic)"
CENSUS=("U.S. Census Bureau place points, 2024 gazetteer","https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip")
RL="https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13"
SRC["rrc"]=("Railroad Commission of Texas pipeline map, crude oil lines",RL)
import csv
PL={}
for r in csv.reader(open("gaz/2024_Gaz_place_national.txt",encoding="utf-8"),delimiter="\t"):
    PL[(r[0],r[3].rsplit(" ",1)[0])]=(r[-1].strip(),r[-2].strip())
def P(st,n): a=PL[(st,n)]; return [float(a[0]),float(a[1])]
def gc(a,b):
    d=L([a,b]); n=max(1,int(d//5)); return [a]+[list(q) for q in g.npts(*a,*b,n)]+[b]
def path(ps): return [q for i,(a,b) in enumerate(zip(ps,ps[1:])) for q in gc(a,b)[(i>0):]]
SK={"type":"Feature","properties":{"note":"straight sketch line, not a mapped route"}}
def sk(ps): return [{**SK,"geometry":{"type":"LineString","coordinates":path(ps)}}]
NOMAP="No company, state, federal or OpenStreetMap line that shows this pipeline was found."
def sketch(slug,ps,names,srcs=(CENSUS,),fit=(),opn=()):
    dump(slug,sk(ps),list(srcs),VL,"This is a straight sketch between known places for the new row. It is not a mapped route.",
      "The line was drawn straight between these points: "+names+".",[NOMAP,"A straight line is shorter than the real pipe, so the length should not be read as a measurement.",*fit],["Replace this when a real map turns up.",*opn],
      method="endpoints_greatcircle",route_notes="CB: route guessed from endpoints")
def mixed(slug,fs,ps,srcs,what,sel,fit=(),opn=()):
    dump(slug,fs+sk(ps),srcs,"low","This is a partly mapped route for the new row. "+what,sel,fit,["The last part is only a straight sketch, so the whole route is rated low.",*opn],route_notes="CB: route from GIS source, last part guessed from endpoints")
def osmx(slug,ids,sel,acc="high",opn=(),fit=(),why="no company, state or federal map found shows it.",fs=None,**x):
    osm(slug,ids,sel,opn,why); q=OUT+slug+"-oil-pipeline.geojson"; d=json.load(open(q)); d["selection"]["accuracy"]=acc; d["selection"]["fit"]+=list(fit); d["selection"].update(x)
    if fs: d["features"]=fs; print("   cut to",round(sum(L(c) for f in fs for c in parts(f["geometry"])),1))
    json.dump(d,open(q,"w"))
def R(op,rx,dia,n=None): return [f for f in F_rrc if f["geometry"] and re.search(op,f["properties"]["OPERATOR"] or "") and re.search(rx,f["properties"]["SUBSYSTEM_NAME"] or "") and f["properties"]["DIAMETER"]==dia]
F_rrc=F("rrc_crude.geojson")

_x={e["id"]:e for l in json.load(open("osm_other2.json")).values() for e in (l.get("elements",[]) if isinstance(l,dict) else l) if e.get("geometry")}
els.extend(_x[i] for i in (563391915,563129487) if i not in {e["id"] for e in els})

# OpenStreetMap, named or clearly the same line
osmx("hooker-clawson-to-mckee",[1305141962,1304934895,1305483537,1304352849],"Pieces used: the four crude oil lines that run from Hooker and Clawson to the McKee refinery.")
osmx("el-dorado",[1212764889],"Line used: El Dorado Pipeline, operator Delek Logistics.")
osmx("port-hudson",[1198068558],"Line used: Port Hudson - Port Allen Line, operator Genesis Pipeline.")
osmx("ten-mile-to-pascagoula",[1107305574,1107305575],"Lines used: Pascagoula Pipeline, operator Plains Pipeline.")
osmx("sweeny",[1047663433,1047663648],"Lines used: the 12-inch and the 24-inch crude lines from Freeport to Sweeny, operator Phillips 66 Pipeline.",fit=["These are two pipes side by side, about 27 miles each. The row counts both."])
osmx("clovelly-meraux",[1256984818,1357591134],"Lines used: Chalmette Line, operator Harvest Midstream.",opn=["OpenStreetMap names Harvest Midstream as the operator. The row has no owner yet, so this is worth checking."])
osmx("bay-marchand-ostrica-alliance",[1257098564,1257098565,1257098568,1257098567],"Lines used: the Bay Marchand, Ostrica and Alliance lines, operator Harvest.",opn=["The mapped line is shorter than the length in the row, so an offshore or branch piece may be missing."])
osmx("puget-sound",[680474895,1352097645,1446123427],"Lines used: the Trans Mountain Puget Sound lines, from the Canadian border to Ferndale and Anacortes.",countries=["united states","canada"])
osmx("roxanna-patoka",[1247344930],"Line used: Woodpat Crude, operator Marathon Pipe Line, from Wood River to Patoka.",acc="medium",opn=["Marathon has a 12-inch and a 22-inch line between these towns. OpenStreetMap draws two lines and gives no pipe size, so this may be the 22-inch one."])
osmx("belle-fourche-baker-alexander",[1425859750],"Line used: Bicentennial to Baker, operator Bridger Pipeline.",acc="medium",opn=["The name and ends match the row, but OpenStreetMap gives 14-inch pipe and about 97 miles. The row says 10-inch and 78 miles.","A second line, Four Bears, is 10-inch and about 77 miles, but it starts farther south at Fryburg, so it was not used."])
osmx("fort-laramie-cheyenne",[563391915,563129487],"Pieces used: two unnamed crude oil lines that together run from Fort Laramie to Cheyenne.",acc="medium",fit=["The federal map draws the Plains line between the same places. The two agree to about 1 mile, and never differ by more than 3 miles."],opn=["OpenStreetMap does not name these lines or their operator."],why="the state and federal maps show it less clearly.")
h=O({1091319346})[0]["geometry"]["coordinates"]; c1,c2,off=cut(h,P("MS","Heidelberg")); print("Heidelberg offset mi",round(off,1))
osmx("soso-to-heidelberg",[1091319346],"Line used: Heidelberg to Langsdale, operator Hunt Crude Oil Supply. It is cut at Heidelberg, and only the part from Soso is used.",fs=one([c1 if h[0][0]<h[-1][0] else c2]))

# State maps
S=merged(W(ids=(2005,)))[0]; S=S if S[0][1]>S[-1][1] else S[::-1]; a,b,off=cut(S,P("WY","Bairoil")); print("Bairoil offset mi",round(off,1))
BT="Line used: operator Sinclair, 8-inch, from Sand Draw past Bairoil to Sinclair. It is cut at Bairoil, and only the part "
dump("sand-draw",one([a]),["wy"],"high",WW,BT+"north of there is used.",[OLD]); dump("bairoil",one([b]),["wy"],"high",WW,BT+"south of there is used.",[OLD])
m=[f for f in mi if "MARATHON" in str(f["properties"]).upper()]; c=parts(m[0]["geometry"])[0]; c=[q[:2] for q in c]; i=max(range(len(c)),key=lambda i:c[i][0]+c[i][1])
dump("marathon-samaria-romulus-to-detroit",one([c[i:]]),["mi"],"high","This is a mapped route for the new row, taken from a Michigan pipeline map.","Line used: operator Marathon. It is cut at the Detroit refinery, and only the part from Samaria is used.",[],["The part left out runs from Romulus to Detroit. It is about 13 miles long and is a separate Marathon line."])
wc=merged(R("GENESIS","WEST COLUMBIA TO WEBSTER",8.63)); wc=max(wc,key=L); wc=wc if wc[0][0]<wc[-1][0] else wc[::-1]
print("WC-Webster",round(L(wc),1),wc[0],wc[-1]); a,b,off=cut(wc,(-95.2516019,29.5088456)); print("Hastings offset",round(off,1),"west",round(L(a),1),"east",round(L(b),1))
tc=[f for f in R("GENESIS","^WEBSTER TO TEXAS CITY",8.63)]; print("8in TC",round(sum(L(c) for f in tc for c in parts(f["geometry"])),1))
b[0]=b[0] if off<1 else b[0]
dump("genesis-texas",R("GEL",'WEBSTER TO TEXAS CITY 18"',18)+tc+one([b]),["rrc",("OpenStreetMap, Hastings","https://www.openstreetmap.org/node/151772227")],"medium","This is a mapped route for the new row, taken from the Texas state pipeline map.","Lines used: Webster to Texas City, 18-inch and 8-inch, and the end of West Columbia to Webster, 8-inch, operator Genesis. The last one is cut near Hastings, so the part from West Columbia is left out.",["The three lines together come close to the 47 miles the company gives. That is why the 8-inch line to Texas City is included."],["The exact place of Hastings Junction was not found. The cut is at the point on the line closest to the town of Hastings."])
# Mapped part plus a straight last part
def holly(slug,dia,town,txend):
    f=R("HOLLY","HOLLY ENERGY PARTNERS OPERATING",dia); k=merged(f); e=min((z for c in k for z in(c[0],c[-1])),key=lambda q:q[0]); print("  state line end",e)
    mixed(slug,f,[e,P("NM",town)],["rrc",CENSUS],"The Texas part comes from the Texas state pipeline map. The New Mexico part is a straight sketch.",f"Line used: operator Holly Energy Partners, {txend}. From the state line the route is drawn straight to {town}.",[],["No map of the New Mexico part was found."])
holly("roadrunner",16,"Lovington","16-inch"); holly("russell-lovington",12.75,"Lovington","12-inch"); holly("russell-hobbs",6.63,"Hobbs","6-inch")
cit=O({1259318382,1122128701,1261891658}); mixed("sour-lake-lake-charles",cit,[max((z for c in merged(cit) for z in (c[0],c[-1])),key=lambda q:q[0]),P("LA","Lake Charles")],[("OpenStreetMap, longest piece","https://www.openstreetmap.org/way/1259318382"),CENSUS],"The Texas part comes from OpenStreetMap, and the Texas state map shows the same line. The Louisiana part is a straight sketch.","Lines used: Gulf Coast Pipeline, operator Citgo Pipeline Company, ways 1261891658, 1122128701 and 1259318382. From the state line the route is drawn straight to the city of Lake Charles.",[],["No map of the Louisiana part was found."])
u=[f for f in ut if str(f["properties"].get("Pipeline"))=="282"]; e=max((z for c in merged(u) for z in(c[0],c[-1])),key=lambda q:q[0])
mixed("running-horse",u,[e,[-108.4697586,36.6990152],[-108.2695133,36.2811477]],["ut",("OpenStreetMap, Morgan Lake","https://www.openstreetmap.org/way/48212127"),("OpenStreetMap, Bisti","https://www.openstreetmap.org/node/9429183305")],"The Utah part comes from the state of Utah pipeline map. The Colorado and New Mexico parts are a straight sketch.","Line used: owner Navajo Nation Oil and Gas, 16-inch. From the state border the route is drawn straight to Morgan Lake and then to Bisti, the two places named in the federal notice.",[],["The company's 2024 sustainability report has a map of this line that could be traced."])
s8=W(ids=(1112,1097,704,697,1038)); e=min((z for c in merged(s8) for z in(c[0],c[-1])),key=lambda q:q[1])
mixed("suncor-rocky-mountain",s8,[e,P("CO","Commerce City")],["wy",CENSUS],"The part from Guernsey to Cheyenne comes from the state of Wyoming pipeline map. The part from Cheyenne to Denver is a straight sketch.","Lines used: operator ConocoPhillips, 8-inch, from Guernsey to Cheyenne. From there the route is drawn straight to Commerce City.",["Suncor bought these lines from ConocoPhillips in 2003, so the map shows the older name."],["The map also shows a second 8-inch pipe and a 12-inch pipe beside this one. They were left out, because the row counts the twin lines once."])

# Federal map
ei("phillips-66-cushing-to-ponca-city","Cushing to Ponca City","Line used: Cushing to Ponca City, operator Phillips 66 Pipeline.")
ei("midway-cushing-to-broome","Coffeyville","Line used: Coffeyville, operator Plains, from Cushing to the Caney area.",[],["The map names the line Coffeyville, so the match rests on the owner and the two ends."])

from shapely.ops import substring
def psub(nm,p1,p2):
    c=LineString([q[:2] for q in max(merged(E(nm)),key=len)]); a,b=[c.project(Point(p)) for p in(p1,p2)]
    print(nm,"offsets",[round(g.inv(*c.interpolate(z).coords[0],*p)[2]/1609,1) for z,p in((a,p1),(b,p2))]); return one([[list(q) for q in substring(c,*sorted((a,b))).coords]])
SJ="San Joaquin Valley"; XM=["ExxonMobil owned the system when the map was made."]; CX=["The cuts are at the points on the line closest to the named towns."]
ei("m55",SJ,"Line used: San Joaquin Valley, operator ExxonMobil, the part between Lost Hills and Taft.",XM,CX+["The mapped line is about 9 miles longer than the row, so one or both cuts may be in the wrong place.","The row ends at Midway station. No location for it was found, so the nearby town of Taft was used."],fs=psub(SJ,P("CA","Lost Hills"),P("CA","Taft")))
ei("m-70",SJ,"Line used: San Joaquin Valley, operator ExxonMobil, the part from Lebec to Torrance.",XM,CX,fs=psub(SJ,P("CA","Lebec"),P("CA","Torrance")))
print("suncor pieces",[(f["properties"]["OBJECTID_1"],f["properties"]["DIAMETER"],[(round(L(c),1),[round(z,2) for z in c[0][:2]+c[-1][:2]]) for c in parts(f["geometry"])]) for f in s8],e)

import geopandas as gpd
b=gpd.read_file("data/boundaries/ne_50m_admin_0_countries.shp"); us=b[b.NAME.str.startswith("United States of")].geometry.iloc[0]
KN=next(f["properties"]["Pipename"] for f in eia if "KIANTONE" in str(f["properties"].get("Pipename")).upper())
k=LineString([q[:2] for q in max(merged(E(KN)),key=len)]).intersection(us); k=max(getattr(k,"geoms",[k]),key=lambda l:l.length); print("kiantone US part",k.coords[0],k.coords[-1])
ei("kiantone",KN,"Line used: Kiantone pipeline, operator Enbridge. It is cut at the Canadian border, and only the United States part is used.",[],["The mapped line is about 10 miles shorter than the row, because the simplified map cuts corners."],fs=one([[list(q) for q in k.coords]]))
# Straight sketches. The first reference is the source that names the two ends.
def nref(slug):
    r=C[slug+"-oil-pipeline"]["refs"]
    for k in ("StartLocation [ref]","Location [ref]","Length [ref]","Status [ref]"):
        if r.get(k): return ("Source that names the two ends",r[k][0])
    raise SystemExit(slug+" no ref")
N=lambda *a:[P(x,y) for x,y in a]
OSMP=lambda n,i:(f"OpenStreetMap, {n}",f"https://www.openstreetmap.org/node/{i}")
USGS=("U.S. Geological Survey place names","https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer")
def sk2(slug,ps,names,extra=(),opn=()):
    sketch(slug,ps,names,srcs=(CENSUS,*extra),opn=opn); q=OUT+slug+"-oil-pipeline.geojson"; d=json.load(open(q)); d["selection"]["refs"].insert(0,nref(slug)[1]); d["selection"]["selection"]+=" The ends of the pipeline are named in "+nref(slug)[1]+" ."; json.dump(d,open(q,"w"))
LA=N(("NM","Lovington"),("NM","Artesia")); LH=P("NM","Loco Hills")
TW=["Several Holly pipes run between these two towns. Their sketches lie on top of each other, because no map shows them apart."]
sk2("lovington-artesia-10-inch",LA,"Lovington and Artesia, New Mexico",opn=TW); sk2("lovington-artesia-8-inch",LA,"Lovington and Artesia, New Mexico",opn=TW)
sk2("barnsdall-beeson-to-artesia",[LA[0],LH,LA[1]],"Lovington, Loco Hills and Artesia, New Mexico. Loco Hills stands in for the Beeson area",opn=TW)
sk2("beeson",[LH,LA[0]],"Loco Hills, the town closest to Beeson Station, and Lovington, New Mexico")
sk2("whites-city",[[-104.135759,32.064421],LA[1]],"the station location given in a 2014 company filing, and Artesia, New Mexico",[("Company filing with station coordinates","https://www.sec.gov/Archives/edgar/data/1283140/000128314014000050/exhibit101-malaga20xartran.htm")])
sk2("hobbs-lovington",N(("NM","Hobbs"),("NM","Lovington")),"Hobbs and Lovington, New Mexico")
sk2("pathfinder",N(("WY","Casper"),("WY","Sinclair")),"Casper and Sinclair, Wyoming")
sk2("marathon-lima-to-canton",N(("OH","Lima"),("OH","Canton")),"Lima and Canton, Ohio")
sk2("cushing-to-ellis-wynnewood",N(("OK","Cushing"),("OK","Wynnewood")),"Cushing and Wynnewood, Oklahoma",opn=["Ellis is not on the sketch, because its location was not found."])
sk2("western-oklahoma",[P("OK","Reydon"),[-98.7787,36.2167]],"Reydon and Orion, Oklahoma",[USGS])
sk2("southern-illinois-connector",N(("IL","Wood River"),("IL","Patoka")),"Wood River and Patoka, Illinois")
sk2("countrymark-enfield-to-mount-vernon",N(("IL","Enfield"),("IN","Mount Vernon")),"Enfield, Illinois and Mount Vernon, Indiana")
sk2("wink-to-crane",N(("TX","Wink"),("TX","Crane")),"Wink and Crane, Texas",opn=["This project was cancelled."])
sk2("uinta-express",[[-110.061828,40.194410],P("UT","Salt Lake City")],"Myton and Salt Lake City, Utah",[USGS],["This project was cancelled."])
sk2("st-james-garyville",N(("LA","St. James"),("LA","Garyville")),"St. James and Garyville, Louisiana",opn=["The two towns are on opposite sides of the Mississippi River."])
sk2("klm",N(("CA","Taft"),("CA","Kettleman City"),("CA","Pittsburg"),("CA","Martinez")),"Taft, Kettleman City, Pittsburg and Martinez, California. Taft stands in for Midway Station")
sk2("san-pablo-bay",N(("CA","Taft"),("CA","Coalinga"),("CA","Martinez")),"Taft, Coalinga and Martinez, California. Taft stands in for the oil fields of Kern County")
