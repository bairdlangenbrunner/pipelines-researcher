import sys,os,pathlib
sys.argv+=[""]
from tr import *
R="<repo>/batches/united-states-oil/staging/"
OUT=pathlib.Path(R+"route-creation-products-20261223/source_geometry"); OUT.mkdir(parents=True,exist_ok=True)
C={c["slug"]:c for c in json.load(open(R+"discovery-products-20261223/staged_new.json"))["candidates"] if c["class"]=="new_row"}
A="https://services.arcgis.com/BJSFD9jkIf27Xnpf/arcgis/rest/services/"
RL="https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13"
SRC={"rrc":("Railroad Commission of Texas pipeline map, refined products lines",RL,"Texas public record"),
"rp":("Railroad Commission of Texas public map viewer","https://www.rrc.texas.gov/resource-center/research/gis-viewer/",""),
"p66":("Phillips 66 public pipeline map",A+"publicpipeupdate/FeatureServer/0","public map; no license stated"),
"mid":("Phillips 66 Midstream map, lines of other companies",A+"Philips_66_Midstream_Map/FeatureServer/1","public map; no license stated"),
"mi":("Michigan petroleum products pipeline map","https://services3.arcgis.com/943LBv9FP414WfDO/arcgis/rest/services/MI_PETROLEUM_PRODUCTS_PIPELINES_SIMPLE/FeatureServer/5","public map; no license stated"),
"in":("Indiana pipeline map, refined products lines",os.environ["INURL"],"public map; no license stated"),
"eia":("U.S. Energy Information Administration petroleum products pipeline map","https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Petroleum_Products_Pipelines_1/FeatureServer/0","U.S. government public domain"),
"gaz":("U.S. Census Bureau place points, 2024 gazetteer","https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip","U.S. government public domain"),
"mx":("INEGI list of Mexican places","https://gaia.inegi.org.mx/wscatgeo/v2/localidades/19/048","Mexican government open data"),
"ca":("Natural Resources Canada geographical names","https://geogratis.gc.ca/services/geoname/en/geonames.json","Open Government Licence - Canada")}
kml=lambda f:("Sunoco pipeline page map file",f"https://www.sunocolp.com/js/kml/{f}.kml","public map; no license stated")
NOBET="No company, permit or state map of this line with usable geometry was found, so the federal map was used. It draws the whole line with only a handful of points, so it shows the general path and can be many miles off in places."
GEN="The company's public map file is simplified. It has few points, so the line can be off by a mile or more between them."
ml=lambda fs:sum(L(c) for f in fs for c in parts(f["geometry"]))
rows=[];done={}
def dump(short,fs,srcs,acc,what,sel,fit=(),opn=(),**x):
    slug=short if short in C else short+"-products-pipeline"
    if slug not in C: print("!! UNKNOWN",slug); return
    if not fs: print("!! EMPTY",slug); return
    SS=[SRC[z] if isinstance(z,str) else z for z in srcs]
    q={"source":SS[0][0],"layer":SS[0][1],"saved":"2026-12-23","accuracy":acc,"refs":list(dict.fromkeys(z[1] for z in SS)),"license":SS[0][2],"what":what,"selection":sel,"fit":list(fit),"open":list(opn),**x}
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
# ---- Texas
allr=lambda rx,st="":[f for f in rrc if f["geometry"] and s(f,"STATUS").startswith(st) and re.search(rx,"|".join(s(f,k) for k in ("OPERATOR","SYSTEM_NAME","SUBSYSTEM_NAME")),re.I)]
tx("casa",T("CITGO","CASA",st="")); tx("greenville-mount-pleasant",allr("GREENVILLE - MT PLEASANT"),"high"); tx("tye-san-angelo",T("DELEK",su="SAN ANGELO",dia={6.63}) or T("DELEK","SAN ANGELO",dia={6.63}))
bi=T("EXXON","BAYTOWN - IRVING",st=""); tx("baytown-irving",bi,opn=["The Texas map marks the pieces south of Hearne as idle."])
tx("baytown-san-antonio",allr("BAYTOWN - SAN ANTONIO","In")); tx("bastrop-austin-airport",T("FLINT","COMMON CARRIER","BATX",st=""))
tx("corpus-christi-dallas-fort-worth",T("FLINT","TEXAS PIPELINE II$")+T("FLINT",su="TEXAS PIPELINE II$") if not T("FLINT","TEXAS PIPELINE II$") else T("FLINT","TEXAS PIPELINE II$"))
tx("corpus-christi-dallas-fort-worth-products-pipeline-line-1",T("FLINT","TEXAS PIPELINE I$") or T("FLINT",su="TEXAS PIPELINE I$")); tx("corpus-christi-delmita",T("FLINT","TEXAS PIPELINE III$") or T("FLINT",su="TEXAS PIPELINE III$"))
tx("midland-orla",T("HOLLY",".","FIN-TEX WEST") or T("HOLLY","FIN-TEX WEST")); tx("big-spring-wichita-falls",T("HOLLY","TRUST AND RIVER") or T("HOLLY",su="TRUST AND RIVER")); tx("big-spring-abilene",T("HOLLY","TRUST X-6") or T("HOLLY",su="TRUST X-6"))
tx("east-houston-hearne",T("MAGELLAN",su="^MAGELLAN PIPE LINE",dia={20.0,20}) ); tx("texas-city-pasadena",T("MARATHON","TEXAS CITY - PASADENA") or T("MARATHON",su="TEXAS CITY - PASADENA"))
ns=lambda rx:[f for f in T("NUSTAR",st="") if re.search(rx,s(f,"SYSTEM_NAME")+"|"+s(f,"SUBSYSTEM_NAME"))]
tx("mckee-amarillo-6-inch",ns("06P")); tx("mckee-amarillo",ns('MCKEE TO AMARILLO 8')); tx("amarillo-lubbock",ns("09P")); tx("san-antonio-east",ns("52P")); tx("san-antonio-south",ns("53P")); sl=allr("NUSTAR.*05P","In"); ok=[f for f in den(K("southlake-products-pipeline")) if f]
okp=[]
for f in ok:
    run=[]
    for q in f["geometry"]["coordinates"]:
        if hit(sl,q[0],q[1],.04):
            if len(run)>1: okp.append(feat(f["properties"],run))
            run=[]
        else: run.append(q)
    if len(run)>1: okp.append(feat(f["properties"],run))
okp=[f for f in okp if ml([f])>3]; print("      southlake fill",show(okp,6))
dump("mckee-southlake",sl+okp,["rrc","rp",kml("southlake-products-pipeline")],"medium","This is a mapped route for the new row, taken from the Texas Railroad Commission's pipeline map. The Oklahoma part comes from Sunoco's public pipeline page.","Texas pieces used: operator NuStar, system 05P SOUTHLAKE PIPELINE. The Texas map stops at the state line, so the part in Oklahoma was filled from the company's map file.",["The Oklahoma part has few points, so it can be off by a mile or more."])
tx("borger-amarillo",T("PHILLIPS 66",su="AM08|AM10") or T("PHILLIPS 66","AM08|AM10"),fit=["Two pipes run side by side. Both are drawn and both are in the length."])
tx("sweeny-pasadena",T("PHILLIPS 66",su="ST12|ST18") or T("PHILLIPS 66","ST12|ST18"),fit=["Two pipes run side by side. Both are drawn and both are in the length."])
tx("hearne-taylor",T("VALERO","SOUTH TEXAS AREA","AUSTIN PRODUCTS") or T("VALERO",su="AUSTIN PRODUCTS")); tx("beaumont-waskom",T("SUNOCO",su="2102301|2102302") or T("SUNOCO","2102301|2102302"))
jn=[f for f in T("SUNOCO|ENERGY TRANSFER",st="") if re.search("2102101|S164|S109|S514S502|SWEETWATER|DELEON|DE LEON|BADEN",s(f,"SYSTEM_NAME")+"|"+s(f,"SUBSYSTEM_NAME"))]
import collections
jt=trace(jn,[-94.05,30.0],P("TX","Midland"))
dump("jc-nolan",jt,["rrc","rp"],"high",WH+"the Texas Railroad Commission's pipeline map.","Pieces used, from east to west: Sunoco 2102101 Hebert to Hull, then Energy Transfer S164 Hull to Corsicana, S109 Corsicana to Sweetwater, and S514S502 Sweetwater to Baden. The map names several of these pieces JC Nolan. The line was cut at Hebert and Midland.",["Two pipes run side by side between Hull and Corsicana. One of them was followed, because the map does not say which one carries JC Nolan diesel."])
ep=T("HOLLY",st=""); ep=[f for f in ep if re.search("EL PASO SYSTEM",s(f,"SYSTEM_NAME")+s(f,"SUBSYSTEM_NAME"))]; ar=P("NM","Artesia"); 
mixed("artesia-el-paso",ep,["rrc"],"Texas pieces used: operator Holly, system EL PASO SYSTEM.",[ar,end(ep,ar)],["Artesia, New Mexico","the nearest end of the Texas line"])
wd=[f for f in T("HOLLY",st="Ab",dia={6.63}) if hit([f],-98.4,34.0,.35)]; du=P("OK","Duncan"); mixed("wichita-falls-duncan",wd,["rrc"],"Texas piece used: operator Holly Energy Partners, 6.63 inch, marked abandoned.",[end(wd,du),du],["the north end of the Texas line","Duncan, Oklahoma"],opn=["The Texas map marks its piece abandoned, while the new row says idled."])
fj=allr("PMI-10","In"); tx("frontera-juarez",fj,"low",fit=["Only the Texas side is drawn. The Texas map stops at the border."],opn=["Add the Mexican part when a map turns up."],countries=["united states","mexico"])
# ---- Phillips 66
ph("borger-denver",PH("^BORGER TO DENVER$")); ph("powder-river",PH("^BORGER ROCKY TO DENVER")); ph("cherokee-east",PH("WOOD RIVER 12/10")); ph("cherokee-north",PH("^ARKANSAS CITY 2 10 IN"),fit=["The map shows two pipes side by side here. Only the 10 inch one is drawn."]); ph("cherokee-south",PH("^CHEROKEE 8 IN"))
ph("gold-line",PH("^GOLD ")); ph("lax-jet-fuel",PH("LAX TURBINE")); ph("paola",PH("PAOLA-KANSAS CITY"),fit=["Two pipes run side by side. Both are drawn and both are in the length."]); ph("pioneer",PH("^PIONEER 12/8")); ph("standish",PH("^SD-14|MARLAND JCT TO CHEROKEE")); ph("yellowstone",PH("^YELLOWSTONE|HELENA TO GREAT FALLS"),"medium",opn=["The company map leaves out a stretch of about 76 miles in western Montana. Find out how products cross it."])
dump("amarillo-albuquerque",[f for f in mid if "ATA" in s(f,"SYS_NAME")],["mid",kml("amarillo-to-albuquerque-product-pipeline")],"medium",WH+"a Phillips 66 map that also shows other companies' lines.","Line used: ATA (Amarillo-Albuquerque).")
# ---- OSM
osm("collins",O("Collins")); osm("parkway",O("Parkway") or O(nm="Parkway")); osm("bengal-16-inch",O(ids={1196066320,1196066326}),opn=["The Convent line may be idle."]); osm("bengal-24-inch",O(ids={1196066319,1196066351,1196066349}))
osm("garyville-zachary",O(nm="Garyville")); osm("nikiski-anchorage",[f for f in O(nm="Kenai.*Anchorage") if ml([f])>4.5]); osm("central-florida-16-inch",O(ids={1036070730})); osm("central-florida-10-inch-jet-fuel",O(ids={1036070724}))
osm("centennial",O(nm="Centennial") or O("Centennial")); osm("fort-smith-little-rock",O(nm="Little Rock Pipeline")); osm("champaign-hammond",O(nm="Champaign-Griffith|Griffith-Hammond"),"low",fit=["OpenStreetMap shows about 100 of the 140 miles. The missing part was left open."]); osm("detroit-metro-access",O("Wolverine","Detroit Metro")); osm("kapolei-honolulu",[f for f in O(nm="Sand Island")]); osm("everglades",[f for f in O("Buckeye Dev",r"^Buckeye Pipeline( \(Jet Fuel\))?$|FLL Pipeline") if hit([f],-80.2,25.95,.4)])
col=O("Colonial"); nm=lambda rx,neg="zzz":[f for f in col if re.search(rx,s(f,"name")) and not re.search(neg,s(f,"name"))]
GB=[-79.9,36.07];ATL=[-84.63,33.87];HOU=[-95.2,29.73]
def colt(short,fs,a,b,ends,acc="high",**x): t_=trace(fs,a,b); used={tuple(c) for f in t_ for c in f["geometry"]["coordinates"]}; raw=[f for f in fs if sum((round(q[0],5),round(q[1],5)) in {(round(u[0],5),round(u[1],5)) for u in used} for q in f["geometry"]["coordinates"][:3]+f["geometry"]["coordinates"][-3:])>1] or fs; osm(short,t_,acc,raw=raw,extra=f"The line was cut at {ends}.",**x)
par=["Several pipes run side by side on parts of this path, and the map does not number them all. Where they are not numbered, any one of them was followed."]
colt("colonial-line-1",nm(".","Line #?2|Roanoke|Augusta|Bainb"),HOU,GB,"Houston and Greensboro",fit=par); colt("colonial-line-2",nm(".","Line #?1|Roanoke|Augusta|Bainb"),HOU,GB,"Houston and Greensboro",fit=par)
colt("colonial-line-3",nm("."),GB,[-74.22,40.63],"Greensboro and Linden",fit=par); colt("colonial-line-4",nm("."),GB,[-76.73,39.17],"Greensboro and the Baltimore area",fit=par)
colt("colonial-knoxville",nm("."),ATL,[-83.98,35.96],"Atlanta and Knoxville"); NV=[-86.87,36.17]; colt("colonial-chattanooga-nashville",nm("."),ATL,NV,"Atlanta and Nashville",fit=["Two pipes share this path. The map shows one line, so the same line is used for Line 20."]); colt("colonial-line-20",nm("."),ATL,NV,"Atlanta and Nashville",fit=["Two pipes share this path. The map shows one line, so the same line is used for the Chattanooga and Nashville row."])
colt("colonial-hampton-roads",nm("."),[-78.25,37.65],P("VA","Chesapeake"),"Mitchell Junction and Chesapeake"); colt("colonial-line-25-montvale",nm("Roanoke"),[-79.73,37.38],[-78.24,37.66],"Montvale and Mitchell Junction")
STA=["No map of this planned line was found. The company's existing line between the same places is used as a stand-in."]
colt("colonial-third-mainline",nm("."),P("LA","Baton Rouge"),ATL,"Baton Rouge and Atlanta","low",fit=STA)
colt("north",O("NuStar"),P("ND","Mandan"),P("MN","Roseville"),"Mandan and Roseville")
SE=O(r"Products \(SE\)|Plantation"); 
for q_ in ("plantation-bremen-knoxville","plantation-knoxville-replacement"): colt(q_,SE,P("GA","Bremen"),P("TN","Knoxville"),"Bremen and Knoxville","high" if "bremen" in q_ else "low",fit=[] if "bremen" in q_ else STA)
wo=O("Wolverine"); wi=[f for f in wo if all(q[0]<-86.4 and q[1]<41.78 for c in parts(f["geometry"]) for q in c)]; wm=M("WOLVERINE")
print("      wol",[(s(f,"name")[:26],round(ml([f])),f["properties"]["osm_way"]) for f in wi],round(ml(wm)))
W=(wi,wm)
# ---- states
dump("whiting-river-rouge",M("BP")+I("Amoco","12"),["mi","in"],"medium",WH+"the Michigan and Indiana state maps.","Lines used: BP lines on the Michigan map, and the Amoco Oil Co. 12 inch line on the Indiana map.")
dump("countrymark-mount-vernon-jolietville",I("Indiana Farm Bureau","8|4"),["in"],"medium",WH+"the Indiana state map.","Lines used: Indiana Farm Bureau Cooperative, 8 inch and 4 inch. That is an earlier name of the CountryMark system.")
dump("rio",I("Shell","8, 12|8|12"),["in"],"low","This is a partly mapped route for the new row, taken from the Indiana state map.","Lines used: Shell Oil, 8 inch and 12 inch, across Indiana.",["Only the Indiana part is drawn. The short ends in Illinois and Ohio are missing."])
fe=lambda *i:den(E(*i))
rl=trace(I("Marathon","10"),[-87.6,39.0],[-84.8,40.7]); ends=fe(164)
def outside(fs,x0,x1):
    o=[]
    for f in fs:
        run=[]
        for q in f["geometry"]["coordinates"]:
            if x0<q[0]<x1:
                if len(run)>1:o.append(feat(f["properties"],run))
                run=[]
            else: run.append(q)
        if len(run)>1:o.append(feat(f["properties"],run))
    return o
xs=[q[0] for f in rl for c in parts(f["geometry"]) for q in c]; oe=outside(ends,min(xs),max(xs)); print("      rl",min(xs),max(xs),show(ends,4),"|",show(oe,4))
dump("robinson-lima",rl+oe,["in","eia"],"medium","This is a mapped route for the new row. The Indiana part comes from the Indiana state map, and the short ends in Illinois and Ohio come from a federal map.","Lines used: Marathon Pipe Line 10 inch on the Indiana map, and federal record 164 outside Indiana.",["The ends in Illinois and Ohio are drawn with few points and can be miles off. They may not meet the Indiana part exactly."])
dump("robinson-louisville",[f for f in I("Marathon","16") if parts(f["geometry"])[0][0][1]<40],["in"],"low","This is a partly mapped route for the new row, taken from the Indiana state map.","Line used: Marathon Pipe Line, 16 inch.",["Only the Indiana part is drawn. The short ends in Illinois and Kentucky are missing."])
dump("wolverine",wm+wi,["mi",("OpenStreetMap",f"https://www.openstreetmap.org/way/{max(wi,key=lambda f:ml([f]))['properties']['osm_way']}","ODbL")],"medium","This is a mapped route for the new row, taken from the Michigan state map. The part in Illinois and Indiana comes from OpenStreetMap.","Lines used: every Wolverine line on the Michigan map, and OpenStreetMap ways "+", ".join(str(f["properties"]["osm_way"]) for f in wi)+".",["This is a system of several branches, so the drawing has several branches too."],odbl=True)
# ---- federal
def cut(short,ids,a,b,ends,**x): ei(short,trace(fe(*ids),a,b,gap=8),ids,f"The line was cut at {ends}.",**x)
cut("allegheny-access",[231],[-83.18,41.11],[-80.33,40.69],"Tiffin and Vanport",fit=["The federal map shows the older Sunoco line on the same way, not the newer pipe itself."])
ei("calnev",E(183),[183],fit=["The 566 miles on the row are a company total for the whole system. The map shows only the main line, about 224 miles."])
ei("calnev-expansion",E(183),[183],fit=["No map of the planned line was found. The existing line on the same way is used as a stand-in."])
ei("cenex",E(166),[166]); cut("east-sparta-heath",[162],[-81.35,40.7],P("OH","Heath"),"East Sparta and Heath"); cut("east-sparta-midland",[162],[-81.35,40.7],[-80.46,40.64],"East Sparta and Midland")
for a_,i_ in {"el-dorado-denver":[64,66,134],"flint-hills-wisconsin":[266,267],"harbor":[226],"heath-dayton":[161],"heath-findlay":[163],"kenova-columbus":[160],"mcpherson-to-council-bluffs":[287],"medicine-bow":[265],"northwest":[190,191],"robinson-champaign":[155],"robinson-mount-vernon":[158],"salvation":[283],"sunoco-montello-buffalo":[221,222],"sunoco-twin-oaks-newark":[224],"whiting-twin-cities":[259],"wood-river-clermont":[329],"wyoming-refining-newcastle":[311]}.items(): ei(a_,E(*i_),i_)
ei("sunoco-philadelphia-montello",E(227,229),[227,229],fit=["The 210 miles on the row count two pipes side by side and two branches. The map shows less of that."])
cut("louisville-lexington",[156],[-85.76,38.25],[-84.50,38.04],"Louisville and Lexington"); cut("moriarty-bloomfield",[264],[-106.05,35.0],P("NM","Bloomfield"),"Moriarty and Bloomfield"); cut("wood-river-champaign",[201],P("IL","Wood River"),P("IL","Champaign"),"Wood River and Champaign")
am=trace(fe(264),[-106.05,35.0],ar,gap=8); print("      am",show(am,3)); eN=end(am,ar)
mixed("artesia-moriarty",am,["eia"],"Federal line used: record 264, south of Moriarty.",[eN,ar],["the south end of the federal line","Artesia, New Mexico"],fit=[NOBET])
# ---- Sunoco files
km("east",K("east-products-pipeline"),"east-products-pipeline"); km("mckee-el-paso",K("el-paso-products-pipeline"),"el-paso-products-pipeline")
mc=K("mckee-colorado-springs-product-pipelines"); csd=[f for f in mc if all(q[1]>38.77 for c in parts(f["geometry"]) for q in c)]
km("colorado-springs-denver",csd,"mckee-colorado-springs-product-pipelines","Only the pieces north of Colorado Springs were used."); km("mckee-colorado-springs",[f for f in mc if f not in csd],"mckee-colorado-springs-product-pipelines","Only the pieces south of Colorado Springs were used.")
# ---- sketches
def skp(short,pl,**x): sk(short,[P(*p) if isinstance(p,tuple) and len(p)==2 else p[2] for p in pl],[(f"{p[1]}, {p[0]}") for p in pl],**x)
CA=dict(src="ca",countries=["united states","canada"])
wh=("Yukon","Whitehorse",[-135.0561,60.7242]);cc=("Yukon","Carcross",[-134.7058,60.1658]);hj=("Yukon","Haines Junction",[-137.5108,60.7536]);bl=("Yukon","Burwash Landing",[-138.99,61.3561]);bc=("Yukon","Beaver Creek",[-140.8797,62.3828])
skp("artesia-roswell",[("NM","Artesia"),("NM","Roswell")]); skp("canol-2",[("AK","Skagway"),cc,wh],**CA)
skp("canol-4",[wh,hj,bl,bc,("AK","Tok"),("AK","Delta Junction"),("AK","Fairbanks")],**CA); skp("haines-to-fairbanks",[("AK","Haines"),hj,bl,bc,("AK","Tok"),("AK","Delta Junction"),("AK","Fairbanks")],**CA)
skp("colonial-georgia-to-florida",[("GA","Bainbridge"),("FL","Monticello")]); skp("delaware-city",[("DE","Delaware City"),("Pennsylvania","Twin Oaks",end(E(224),[-75.42,39.84]))],fit=["The Twin Oaks point is the end of another line on the federal map, because the Census list has no Twin Oaks point."] )
skp("olympic-cross-cascade",[("WA","Woodinville"),("WA","Pasco")]); skp("providence-springfield",[("RI","East Providence"),("MA","Springfield")]); skp("shell-new-mexico",[("TX","Odessa"),("NM","Jal"),("NM","Bloomfield")]); skp("sunoco-montello-syracuse",[("PA","Kingston"),("NY","Syracuse")]); skp("wynnewood-refined",[("OK","Ardmore"),("OK","Wynnewood")])
if os.environ.get("SC"): skp("dos-aguilas",[("TX","Robstown"),("TX","Laredo"),("Nuevo León","Santa Catarina",json.loads(os.environ["SC"]))],countries=["united states","mexico"],src="mx")
se=O(ids={379198578}); lo=P("ME","Limestone"); mixed("searsport-to-loring",se,[("OpenStreetMap","https://www.openstreetmap.org/way/379198578","Open Database License (ODbL), credit OpenStreetMap contributors")],"Way number used: 379198578, Searsport towards Dow.",[end(se,lo),lo],["the north end of the mapped piece","Limestone, Maine"],odbl=True)
print("DONE",len(done),"missing",[k.replace("-products-pipeline","") for k in C if k not in done])
