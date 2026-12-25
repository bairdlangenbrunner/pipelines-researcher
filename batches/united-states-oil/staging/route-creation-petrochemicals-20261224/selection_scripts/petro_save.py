from base import *
import base
from chemosm import ALL
base.OUT=OUT=pathlib.Path(R+"route-creation-petrochemicals-20261224/source_geometry"); OUT.mkdir(parents=True,exist_ok=True)
base.C=C={c["slug"]:c for c in json.load(open(R+"discovery-petrochemicals-20261224/staged_new.json"))["candidates"] if c["class"]=="new_row"}
def uq(fs):
    seen=set();o=[]
    for f in fs:
        k=json.dumps(sorted((lambda c:min(c,c[::-1]))([[round(q[0],5),round(q[1],5)] for q in c]) for c in parts(f["geometry"])))
        if k not in seen: seen.add(k);o.append(f)
    return o
al=lambda rx,op=".",st="In S":uq([f for f in rrc if re.search(rx,s(f,"SYSTEM_NAME")+"|"+s(f,"SUBSYSTEM_NAME")) and re.search(op,s(f,"OPERATOR")) and s(f,"STATUS").startswith(st)])
o=lambda *k:[f for f in ALL if f["properties"]["osm_way"] in k]
W=lambda i:(("OpenStreetMap, longest piece" ),f"https://www.openstreetmap.org/way/{i}","Open Database License (ODbL), credit OpenStreetMap contributors")
def both(slug,ways,tex,acc="high",fit=(),opn=()):
    k=sorted({(s(f,"OPERATOR"),s(f,"SYSTEM_NAME"),s(f,"SUBSYSTEM_NAME")) for f in tex})
    lid=max(o(*ways),key=lambda f:ml([f]))["properties"]["osm_way"]
    dump(slug,o(*ways)+tex,[W(lid),"rrc","rp"],acc,WH+"OpenStreetMap in Louisiana and the Texas Railroad Commission's pipeline map in Texas.",
      "OpenStreetMap way numbers used: "+", ".join(map(str,ways))+". Texas pieces: "+"; ".join(f"operator {a}, system {b}, subsystem {c}" for a,b,c in k)+".",fit,opn,odbl=True)
NM=["The state map does not name the product. The line was matched by its operator, name and end points."]
both("evangeline-ethylene-pipeline",[1196875200,1196875199],al("BPP-100","BOARDWALK"),fit=["OpenStreetMap labels its two pieces Evangeline Pipeline, ethylene, 16 inch."])
both("mont-belvieu-napoleonville-ethylene-pipeline" if "mont-belvieu-napoleonville-ethylene-pipeline" in C else next(k for k in C if "napoleonville" in k or k.startswith("shell-deer")),[1196267277,1196304884],al("TEXAS-LOUISIANA ETHYLENE"),fit=["OpenStreetMap labels its pieces Texas-Louisiana Ethylene Pipeline."])
both("lou-tex-propylene-pipeline",[1196267276,1196304886],al("LOUTEX PROPYLENE"),fit=["Both maps give the line the Lou-Tex Propylene name."])
tx("mont-belvieu-longview-ethylene-pipeline",al("LONGVIEW","BUCKEYE"),fit=NM)
tx("ingleside-markham-ethylene-pipeline",al("INGLESIDE TO MARKHAM TRANSMISSION"),fit=NM)
tx("gregory-markham-ethylene-pipeline",al("ROBSTOWN TO MARKHAM","HEP OLEFINS"),fit=[*NM,"The map calls it Robstown to Markham, although the company says it starts at Gregory."],opn=["Check whether the south end is Gregory or Robstown."])
bd=al("BOP JUNCTION.*CHEEK|CHEEK J.*ISP","EXXONMOBIL"); bd=[f for f in bd if "BUTADIENE" in s(f,"SYSTEM_NAME")]
print("butadiene",[(s(f,"SUBSYSTEM_NAME"),round(ml([f]),1),f["geometry"]["coordinates"][0][:2] if f["geometry"]["type"]=="LineString" else "") for f in bd])
tx("exxonmobil-texas-butadiene-pipeline",bd,"medium",["These are the two pieces that make the through line. The state map also shows branches in the same butadiene system, to Orange, to Highway 347 and to a tank terminal. They were not used."],["Check which branches the row's 90 miles includes."])
tx("la-porte-propylene-pipeline",al("LA PORTE #22"),fit=NM)
tx("taurus-propylene-pipeline",uq([f for f in rrc if s(f,"T4PERMIT").zfill(5)=="10534"]),fit=["The map calls it Webster to Formosa Plastics, under permit 10534. Formosa's plant is at Point Comfort.",*NM[:1]])
tx("mont-belvieu-tyler-propylene-pipeline",al("GLPL6","MUSTANG")+al("GCPL6","EASTMAN"),fit=[*NM,"The map shows two operators, Mustang and Eastman, for the two halves."])
tx("sabine-propylene-pipeline",al("SABINE PROPYLENE"),"low",["The map covers only the Texas part, from Port Arthur to the state line. The Louisiana part is missing, so the whole route is rated low. The Texas part itself is accurate."],["Find the last 10 or so miles, to the Lake Charles line in Cameron Parish."])
osm("sorrento-breaux-bridge-propylene-pipeline",o(1182408325),fit=["OpenStreetMap labels it Sorrento Pipeline, propylene, 10.75 inch. The company's report gives 10 inch."])
be=al("ANSI900 CLASS ETHYLENE","ENTERPRISE"); bo=o(1112678687)
dump("mont-belvieu-bayport-ethylene-pipeline",be+bo,["rrc","rp",W(1112678687)],"medium",WH+"the Texas Railroad Commission's pipeline map and OpenStreetMap.","Texas piece: operator Enterprise Products, system MONT BELVIEU SYSTEM, subsystem ANSI900 CLASS ETHYLENE PIPELINE. OpenStreetMap way 1112678687, Baystar Bayport Lateral, gives the south end.",["The mapped pieces do not join. The part between Morgans Point and Bayport is missing.","The state map gives 16 inch pipe and the row says 12 inch, so this may not be the exact pipe."],["Confirm the pipe and find the missing part."],odbl=True)
# North Dean: labelled OSM pieces, and the gas line it runs beside for the unmapped middle
ag=json.load(open("../chem/agua.geojson"))["features"]
nd=[1092796867,1049077423,1110737729,1112679800,1116497751]
import networkx
mid=trace(ag,[-95.84,29.12],[-95.22,29.55],gap=1); print("middle",round(ml(mid),1))
for f in mid: f["properties"]={"note":"middle part taken from the Agua Dulce to Sabine gas line, which the labeled pieces follow"}
dump("north-dean-propylene-pipeline",o(*nd)+mid,[W(1049077423),"rrc","rp"],"medium",WH+"OpenStreetMap, with the middle filled in from a gas line in the same corridor.","OpenStreetMap way numbers used: "+", ".join(map(str,nd))+". The middle is Enterprise's 30-inch gas line, subsystem AGUA DULCE - SABINE LINE, on the Texas Railroad Commission's map.",
 ["OpenStreetMap labels the pieces North Dean System, or Formosa Plastics to Mont Belvieu. The last 10 miles at Mont Belvieu carry no name.",f"About {ml(mid):.0f} miles in the middle are not mapped as propylene. The labeled pieces on both sides stay within about 200 feet of the gas line, so that line was followed.","The Texas Railroad Commission's map shows no propylene-size liquids line along most of this path, so the OpenStreetMap label could be old.","It runs 2 to 9 miles from the Taurus line for most of the way, which suggests two separate pipes."],
 ["Confirm that this pipe is still in propylene service."],odbl=True)
def g_(st,n): return P(st,n)
sk("magnolia-ethylene-pipeline",[g_("TX","Mont Belvieu"),g_("LA","Lake Charles")],["Mont Belvieu","Lake Charles"])
sk("lake-charles-pgp-propylene-pipeline",[g_("TX","Orange"),g_("LA","Lake Charles")],["Orange","Lake Charles"],fit=["OpenStreetMap shows a 4 mile propylene branch west of Lake Charles, way 1196267284, that belongs to the Lou-Tex line. It was not used."])
cp=["Baton Rouge","Port Allen","Addis","Plaquemine","St. Gabriel","Donaldsonville","St. James"]
sk("choctaw-ethylene-pipeline",[g_("LA",x) for x in cp],cp,fit=["The system is a network of short lines between plants, not one line. This sketch only joins the parts of the river the tariff names."],opn=["The tariff lists parishes. The towns were chosen to stand for them."])
print("missing",set(C)-set(base.done))
