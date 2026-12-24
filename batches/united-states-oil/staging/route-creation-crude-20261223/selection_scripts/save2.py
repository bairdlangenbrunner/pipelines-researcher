import sys,json; sys.path.insert(0,"<local folder>//gis"); from look import *
OUT="batches/united-states-oil/staging/route-creation-crude-20261223/source_geometry/"
WL="https://gis.deq.wyo.gov/arcgis/rest/services/RS_RMP_WEB_MAP/WY_BLM_WPCI_ELECTRIC_COMPARE/MapServer/279"
UL="https://services5.arcgis.com/Mc2lczOZGUNC7Ov5/arcgis/rest/services/ENERGY_AND_MINING_Oil_and_Gas/FeatureServer/17"
ML="https://services3.arcgis.com/943LBv9FP414WfDO/arcgis/rest/services/LIQUID_TRANSMISSION_PIPELINES_CRUDE_SIMPLE_MI/FeatureServer/15"
EL="https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Crude_Oil_Trunk_Pipelines_1/FeatureServer/0"
LL="https://libertybridgepipeline.com/wp-content/uploads/2026/09/Liberty-Bridge-Project-Map2.pdf"
SRC={"wy":("State of Wyoming pipeline map, crude oil lines, on the Department of Environmental Quality map server",WL),"ut":("State of Utah oil and gas pipeline map",UL),"mi":("Michigan crude oil transmission pipeline map",ML),"eia":("U.S. Energy Information Administration crude oil trunk pipeline map",EL)}
wy=F("wydeq.geojson"); ut=F("ut.geojson"); mi=F("mi.geojson"); eia=F("eia.geojson")
def W(op="",nm=None,dia=None,st="Act",ids=None):
    return [f for f in wy if f["geometry"] and (p:=f["properties"])["OPER_NM"].startswith(op) and (nm is None or p["PIPELN_NM"].strip().lower().startswith(nm) if nm!="" else p["PIPELN_NM"].strip()=="") and (dia is None or str(p["DIAMETER"]) in dia) and p["PIPE_STATU"].strip()==st and (ids is None or p["OBJECTID_1"] in ids)]
def E(n): return [f for f in eia if (f["properties"].get("Pipename") or "")==n]
def one(cs): return [{"type":"Feature","properties":{"note":"cut at the end point named in the selection"},"geometry":{"type":"LineString","coordinates":c}} for c in cs]
def merged(fs):
    P=[LineString([q[:2] for q in c]) for f in fs for c in parts(f["geometry"]) if len(c)>1]; k=linemerge(P); return [list(map(list,q.coords)) for q in getattr(k,"geoms",[k])]
def cut(c,pt):
    d=[g.inv(q[0],q[1],*pt)[2]/1609 for q in c]; i=min(range(len(c)),key=d.__getitem__); return c[:i+1],c[i:],d[i]
def dump(slug,fs,srcs,acc,what,sel,fit=(),opn=(),**x):
    n,l=SRC[srcs[0]] if srcs[0] in SRC else srcs[0]
    refs=[(SRC[s] if s in SRC else s)[1] for s in srcs]
    s={"source":n,"layer":l,"saved":"2026-12-23","accuracy":acc,"refs":refs,"license":"public map; no license stated","what":what,"selection":sel,"fit":list(fit),"open":list(opn),**x}
    json.dump({"type":"FeatureCollection","selection":s,"features":fs},open(OUT+slug+"-oil-pipeline.geojson","w"))
    w=float(C[slug+"-oil-pipeline"]["values"]["LengthKnown"]); t=sum(L(c) for f in fs for c in parts(f["geometry"])); v=sum(len(c) for f in fs for c in parts(f["geometry"])); print(f"{slug:32}{t:7.1f} vs {w:6.1f} {t/w:.2f} points per mile {v/t:.2f}")
WW="This is a mapped route for the new row, taken from the state of Wyoming pipeline map."
OLD="The Wyoming map uses company names from the 1990s and 2000s, so the line was matched on its old operator, its pipe size and its ends."
dump("casper-sinclair",W("SINCLAIR","casper to sinclair",("10",)),["wy"],"high",WW,"Pieces used: operator Sinclair, line name Casper to Sinclair Crude, 10-inch.",[OLD,"An 8-inch line on the same path is left out because the new row is the 10-inch line."])
a=merged(W(ids=(82,83))); assert len(a)==1; a=a[0]; a=a if a[0][0]<a[-1][0] else a[::-1]
sp=merged(W(ids=(85,)))[0]; j=min((sp[0],sp[-1]),key=lambda q:min(g.inv(*q,*r)[2] for r in a)); n_,s_,off=cut(a,j); print("junction offset mi",round(off,2))
SN="operator Sinclair, line name Cheyenne to Casper Crude Lines, 10-inch"
dump("guernsey-casper",one([n_,sp]),["wy"],"high",WW,f"Pieces used: {SN}. The line is cut where the branch to Guernsey leaves it, and only the part from there to Casper is used, with the branch.",[OLD])
dump("cheyenne-guernsey",one([s_,sp]+merged(W(ids=(84,)))),["wy"],"high",WW,f"Pieces used: {SN}. The line is cut where the branch to Guernsey leaves it, and only the part from there to Cheyenne is used, with the branch.",[OLD],["The Guernsey branch, about 14 miles, is also part of the Guernsey to Casper route."])
dump("red-butte",W("RED BUTTE")+W("MARATHON",dia=("6","8")),["wy"],"medium",WW,"Pieces used: operator Red Butte Pipeline, 12, 14 and 16-inch, and operator Marathon, 6 and 8-inch, in the Big Horn Basin.",["Marathon owned Red Butte when the map was made, so its own lines in the basin were counted as part of the system."],["The Marathon pieces were included on ownership and pipe size, not because the map names them Red Butte. Please check them."])
dump("slc-core",W("ROCKY","salt lake city gathering")+W("ROCKY","",("8","10")),["wy"],"medium",WW,"Pieces used: operator Rocky Mountain Pipeline System, line name Salt Lake City Gathering, 4 and 8-inch, and the same operator's unnamed 8 and 10-inch lines around Wamsutter.",["Rocky Mountain Pipeline System belonged to Plains, which sold this system to Andeavor in 2018.","The 575 miles in the new row is the whole system with its branches. The main line from Fort Laramie to Wahsatch is shorter."],["The map does not use the name SLC Core. The match rests on the seller, the path and the ends."])
b=E("Butte pipeline"); c=merged(b)[0]; c=c if c[0][1]>c[-1][1] else c[::-1]; k=W("BUTTE"); top=max((q for f in k for z in parts(f["geometry"]) for q in z),key=lambda q:q[1]); ln=LineString(c); from shapely.geometry import Point; from shapely.ops import substring; m_=[list(q) for q in substring(ln,0,ln.project(Point(top[:2]))).coords]; print("butte join offset mi",round(g.inv(*m_[-1],*top[:2])[2]/1609.344,2))
NOBET="No company, permit or state map of this line with usable geometry was found, so the federal map was used. It draws the whole line with only a handful of points, so it shows the general path and can be many miles off in places."
dump("butte",k+one([m_]),["wy","eia"],"low",WW[:-1]+" for the Wyoming part and from a federal map for the Montana part.","Pieces used: operator Butte, 16-inch, in Wyoming, and the federal line named Butte pipeline north of the Wyoming border. Federal map: "+EL,[NOBET.replace("this line","the Montana part")])
def ei(slug,nm,desc,fit=(),opn=(),fs=None): dump(slug,fs or E(nm),["eia"],"low","This is a simplified route for the new row, taken from a federal map.",desc,[NOBET,*fit],opn)
ei("front-range","Front Range","Line used: Front Range, operator CHS Energy.",["The company gives three different lengths: 389, over 320 and about 295 miles. The mapped line fits the shorter two, so the 389 miles may include branches."],["The Cut Bank and Great Falls branches are not on this map."])
MID=["OpenStreetMap has a much more detailed line for about two thirds of this pipeline, but nothing between about Wilmington and the area north of Decatur, Illinois. It could replace those parts later."]
ei("chicap","Chicap","Line used: Chicap, operator Enbridge.",[],MID); ei("mustang","Mustang","Line used: Mustang, operator Enbridge.",[],MID)
ei("line-200","Junction to Rodeo Refinery","Line used: Junction to Rodeo Refinery, operator Phillips 66 Pipeline.")
ei("line-o","Buxton to Borger","Line used: Buxton to Borger, operator Phillips 66 Pipeline.",[],["The mapped line starts near Buxton, a few miles west of Cushing."])
ei("magnolia","Magnolia","Line used: Magnolia, operator Delek Logistics."); ei("west-texas-gulf","West Texas Gulf","Lines used: West Texas Gulf, operator Sunoco, main line and the Longview branch.",["The Texas state map was checked first. It does not show a line under this name with the right pipe sizes."])
def seg(nm,p1,p2):
    c=max(merged(E(nm)),key=len); i,k_=[min(range(len(c)),key=lambda i:g.inv(*c[i][:2],*p)[2]) for p in(p1,p2)]; print(nm,"end offsets",[round(g.inv(*c[z][:2],*p)[2]/1609,1) for z,p in((i,p1),(k_,p2))]); i,k_=sorted((i,k_)); return one([c[i:k_+1]])
ei("osage","Osage","Line used: Osage, operator Magellan. It is cut at Cushing, so the part that runs on toward Tulsa is left out.",fs=seg("Osage",(-96.75,35.94),(-96.88,37.80)))
ei("phillips-66-oklahoma-mainline","Ponca City - Wichita Falls","Line used: Ponca City to Wichita Falls, operator Phillips 66 Pipeline. It is cut at Wichita Falls, so the part that runs farther into Texas is left out.",fs=seg("Ponca City - Wichita Falls",(-97.08,36.68),(-98.53,33.95)))
u=[f for f in ut if f["geometry"] and "Chevron" in str(f["properties"]["Owner"]) and f["properties"]["Product"]=="Petroleum" and f["properties"]["Diameter"].startswith("10")]
dump("chevron-rangely-salt-lake",u+[f for f in ut if str(f["properties"].get("Pipeline"))=="1241"],["ut"],"high","This is a mapped route for the new row, taken from the state of Utah pipeline map.","Pieces used: owner Chevron Pipe Line, crude oil, 10-inch, with one 8-inch piece near Roosevelt that closes the path.",[],["The map stops at the Utah border, so the last miles to Rangely in Colorado are missing."])
dump("marysville-toledo",[f for f in mi if "ENERGY TRANSFER" in map(str,f["properties"].values())],["mi"],"high","This is a mapped route for the new row, taken from a Michigan pipeline map.","Pieces used: all lines of operator Energy Transfer.",[],["The map ends near the Ohio line, so the last miles into Toledo are missing."])
t=json.load(open("lb2.geojson"))["features"]; r=json.load(open("lb2.json"))
dump("liberty-bridge",t,[("Liberty Bridge project map, published by the company in September 2026",LL)],"medium","This is a route for the new row, traced from the map on the project's own website.","The line drawn in the PDF was copied point by point and placed on the ground with nine state corners. The corner positions come from the U.S. Census Bureau state boundary file.",["The nine corners fit to within about 1.4 miles. The company draws the line with only 18 points, so it shows the corridor and not the exact path."],["The project is proposed, so the path can still change."],method="traced",georef=r,route_notes="CB: route traced from company project map")

els=[e for e in json.load(open("osm.json"))["elements"] if e.get("type")=="way" and e.get("geometry")]
def O(ids): return [{"type":"Feature","properties":{"osm_way":e["id"],**e.get("tags",{})},"geometry":{"type":"LineString","coordinates":[[q["lon"],q["lat"]] for q in e["geometry"]]}} for e in els if e["id"] in ids]
def gen(b): return [e["id"] for e in els if "Genesis" in e["tags"].get("operator","") and b[0]<e["geometry"][0]["lon"]<b[1] and b[2]<e["geometry"][0]["lat"]<b[3]]
OS=("OpenStreetMap","https://www.openstreetmap.org/"); LIC="Open Database License (ODbL), credit OpenStreetMap contributors"
def osm(slug,ids,sel,opn=(),why='no company, state or federal map found shows it.'):
    f=O(set(ids)); assert len(f)==len(set(ids)); big=max(f,key=lambda x:L(x["geometry"]["coordinates"]))["properties"]["osm_way"]; dump(slug,f,[("OpenStreetMap, longest piece",f"https://www.openstreetmap.org/way/{big}")],"high","This is a mapped route for the new row, taken from OpenStreetMap.",sel,["OpenStreetMap was used because it draws this line in detail and "+why],[*opn],license=LIC,odbl=True)
    print("  ids",sorted(ids)); [print("   ",x["properties"].get("name"),x["properties"].get("description","")[:80]) for x in f if x["properties"].get("description")]
    big=max(f,key=lambda x:L(x["geometry"]["coordinates"]))["properties"]["osm_way"]; q=OUT+slug+"-oil-pipeline.geojson"; d=json.load(open(q)); d["selection"]["refs"]=[f"https://www.openstreetmap.org/way/{big}"]; d["selection"]["selection"]+=" Way numbers: "+", ".join(map(str,sorted(set(ids))))+"."; json.dump(d,open(q,"w"))
osm("jay",gen((-88.4,-86.6,30.5,31.6)),"Pieces used: every line of operator Genesis Pipeline in southern Alabama and the Florida panhandle, from Castleberry and Black Jack Creek to Jay and on to Saraland.")
osm("mississippi",gen((-90.6,-88,30.8,32.6)),"Pieces used: every line of operator Genesis Pipeline in Mississippi, from Soso to Gwinville, Mallalieu and Liberty, with the branches.",["OpenStreetMap marks the first Soso to Gwinville line and the Merit to Martinville line as idled. The row counts them as part of the system."],why="no company or state map was found. The federal crude oil map shows only about 168 miles of it, with few points.")
osm("bonefish",[1256984800+i for i in (20,21,22,23,25,27,28,30,33)],"Pieces used: the lines named Bonefish Pipeline, operator Crescent Midstream, from the Empire area to St. James.",["Three pieces are drawn twice in OpenStreetMap and are used once. Two other lines with the same name, near Baton Rouge and Morgan City, do not connect and are left out."])
t=[f for f in E("Western Refining Pipeline") if f["properties"]["FID"]==149]; c=t[0]["geometry"]["coordinates"]; i=next(i for i,q in enumerate(c) if abs(q[0]+107.62)<.01)
ei("texnew-mex","Western Refining Pipeline","Line used: Western Refining Pipeline, operator Western Refining, the main line from the Star Lake area to southeast New Mexico. The part northwest of Star Lake is left out.",["The company describes about 299 miles of main line and a separate 76 mile piece to T Station. The mapped line matches the main line."],["The 76 mile piece to T Station in Eddy County is not on this map, so the route is not complete."],fs=one([c[:i+1]]))
