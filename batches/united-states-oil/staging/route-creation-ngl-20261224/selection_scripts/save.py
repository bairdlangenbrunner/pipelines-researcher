from base import *
import base
_E=F("eia.geojson"); E=lambda *k:[f for f in _E if int(s(f,"FID")) in k]
base.E=E
mid=[f for f in F("../prod/st_p66_2.geojson") if f["geometry"]]; pub=[f for f in F("../prod/st_p66pub_0.geojson") if f["geometry"]]
MW=lambda k:[f for f in F("mw_MarkWest_Appalachia_OH_PA_and_WV_Pipelin_0.geojson") if int(s(f,"FID"))==k]
def uq(fs):
    seen=set();o=[]
    for f in fs:
        k=json.dumps(sorted((lambda c:min(c,c[::-1]))([[round(q[0],5),round(q[1],5)] for q in c]) for c in parts(f["geometry"])))
        if k not in seen: seen.add(k);o.append(f)
    return o
al=lambda rx,op=".",st="In S":uq([f for f in rrc if re.search(rx,s(f,"SYSTEM_NAME")+"|"+s(f,"SUBSYSTEM_NAME")) and re.search(op,s(f,"OPERATOR")) and s(f,"STATUS").startswith(st)])
M=lambda rx:uq([f for f in mid if re.search(rx,s(f,"SYSTEM"))])
def mi(short,fs,acc="high",fit=(),opn=()):
    dump(short,fs,["mid"],acc,WH+"the Phillips 66 Midstream map.","Lines used: "+"; ".join(sorted({s(f,"SYSTEM") for f in fs}))+".",fit,opn)
big=lambda fs,m:[f for f in fs if ml([f])>m]
# Texas
tx("dewpoint",al("DEW POINT (20|12) INCH")); tx("brandywine",al("BRANDYWINE 20 INCH")); tx("brenham",al('6" BRENHAM NGL')); tx("markham",al('6" MARKHAM NGL'))
sh=al('6" SHERIDAN NGL'); tx("sheridan",trace(sh,[-96.63,29.47],[-95.70,29.72]),"medium",["The state map shows 105 miles of this 6-inch line, running past Houston to the Pasadena area. The row's 66 miles does not say where it ends. The first 66 or so miles from the Sheridan plant were used."],["Check which end point the 66 miles refers to."])
tx("freedom",al("FREEDOM 8")); tx("justice",al("JUSTICE 20")); tx("mariner-south",al("^BAD^|MONT BELVIEU TO HWY 146 TRAP|21044 |21045 "),fit=["These are the 14-inch and 16-inch pieces of the older line. The map does not name them Mariner South. They were chosen because they run from Mont Belvieu to Nederland and add up to the row's length.","The separate 20-inch Mariner South 2 line was not used."]); tx("orbit-ethane",al("S603|S615")); tx("spirit",al("SPIRIT 8"))
tx("seminole",al("SEMINOLE MAINLINE|GAINES STATION TO CHAP|SOUTH TIE-IN SITE TO MTBV","ENTERPRISE"))
tx("southeast-texas-port-arthur",al("PORT ARTHUR TO WEST STORAGE"),"medium",["OpenStreetMap labels a line in this corridor as ethylene, so the product is not confirmed by the map."])
tx("enterprise-high-purity-isobutane",al('PORT NECHES 8"'),fit=["OpenStreetMap also labels this line isobutane."])
tx("targa-galena-park-lpg-expansion",[f for f in al("MT. BELVIEU TO GALENA PARK SYSTEM","TARGA")],"medium",["The row is a planned line. The route is Targa's existing 20-inch line between the same two places, because no route for the new line has been published."],["Replace this when the new line is mapped."])
tx("seabreeze",uq([f for f in rrc if s(f,"SYSTEM_NAME")=="SEABREEZE SYSTEM" and f["properties"]["DIAMETER"] in(8.63,10.75)]),fit=["The state map marks the last 12 miles of 8-inch pipe toward Point Comfort as abandoned. The other 41 miles are in service."],opn=["Check whether the row's 56 miles still includes the abandoned part."])
tx("wilbreeze",al("^SEABREEZE - WILBREEZE SYSTEM.WLB-1$"))
hs=uq([f for f in rrc if "ENTERPRISE PROD" in s(f,"OPERATOR") and s(f,"STATUS").startswith("In S") and s(f,"SYSTEM_NAME") in("PASADENA","MORGANS POINT") or re.search('MTBV TO CHANNELVIEW|MTBV EAST TO MORGANS|PDH 2 TO EHT',s(f,"SUBSYSTEM_NAME"))])
hs=[f for f in hs if not re.search("ETHYLENE|TEXAS CITY|PROPYLENE|PGP|RGP",s(f,"SUBSYSTEM_NAME"))]
tx("houston-ship-channel",hs,"medium",["The company does not list which pipes make up the 320 miles. The pieces are Enterprise's lines from Mont Belvieu to the ship channel terminals and plants."],["Some pieces may belong to other Enterprise systems."])
tx("sweeny",al("GOLF COURSE TO CLEMENS 20IN ETHANE"),"medium",["The size and the two ends match the tariff. Several other Phillips 66 lines share the same corridor, so the exact pipe is not certain."])
# Phillips 66
mi("c2g-ethane",M("BLUEFISH C2G")); mi("blue-line",M("BLUE LPG")); mi("river-parish",M("RIVER PARISH")); mi("southern-hills",M("SOUTHERN HILLS")); mi("texas-panhandle-y1-y2",M("TEXAS PANHANDLE NGL")); W=M("WATTENBURG"); mi("wattenberg",W)
ph("medford-ponca-city",[f for f in pub if "PBC-ONLY 4" in s(f,"LINE_DESCRIPTION")])
mi("brown-line",trace(M("PONCA PRODUCT"),[-97.09,36.68],[-97.24,37.65]))
pr=[f for f in big(M("POWDER RIVER"),100) if ml([f])<300]
prn=trace(den(E(83)),[-105.36,42.79],[-105.41,43.61])
pr=[feat(f["properties"],c) for f in pr for c in parts(f["geometry"]) if max(q[1] for q in c)>39.5]  # drop pieces in southeast Colorado
dump("powder-river",pr+prn,["mid","eia"],"low",WH+"the Phillips 66 Midstream map and a federal map.","The Phillips 66 map gives the part from near Douglas, Wyoming to Weld County, Colorado. The federal map (record 83, Powder River) gives the part north of Douglas.",["The federal part is simplified and can be miles off.","The Phillips 66 map also shows a 357 mile part south to Texas. It was not used, because the row ends in Weld County."],["The last miles to Sage Creek, Wyoming are missing."])
# OSM
o=lambda *k:O(ids=set(k))
osm("garden-creek",o(1258237763)); osm("demicks-lake",o(1425933007)); osm("andeavor-bakken",o(1258602942,1425693236,1425789624,1425693241)); osm("promix",o(1197175355,1197175353,1197175359,1197175367)); osm("cayenne",o(1256871778,1256932828))
la=o(1196267275,1196304885); lt=al('LOUTEX NGL 12"')
dump("lou-tex",la+lt,[("OpenStreetMap, longest piece","https://www.openstreetmap.org/way/1196267275","Open Database License (ODbL), credit OpenStreetMap contributors"),"rrc"],"high",WH+"OpenStreetMap in Louisiana and the Texas Railroad Commission's map in Texas.",'Way numbers used: 1196267275, 1196304885. Texas piece: operator Enterprise Products, system LOUTEX NGL, subsystem LOUTEX NGL 12".',odbl=True)
osm("louisiana-pipeline-system",O("Enterprise","Sorrento|Teb"),"low",["The map covers only the Mississippi River end of the system. The lines from Henry west to Lake Charles and north to Breaux Bridge are missing."],["The row is a network of 930 miles. Find the rest of the lines."])
osm("sherwood-majorsville",o(1044571033),"medium",["The map line is 40 miles and the row is 27 miles. The two plants are about 28 miles apart in a straight line, so the row's 27 miles looks too short."],["Check the row's length."])
# FracTracker
def ft(short,fs,k,sel,acc="medium",fit=(),opn=()): dump(short,fs,[k],acc,WH+"a FracTracker Alliance map.",sel,fit,opn)
ft("mariner-east-2x",[f for f in F("mw_Mariner_East_Technical_Deficiency_9.geojson") if s(f,"OBJECTID")=="2"],"me","Line used: PPP Spread 2-6 - 16in Pipeline.","high",["The map copies the alignment in the state permit files for Mariner East. This is the 16-inch line."])
ft("majorsville-houston-ethane",MW(53),"mw","Line used: record 53, between Majorsville and Houston, Pennsylvania.","medium",["The map line is 26 miles and the row is 34 miles."],["Find out why the lengths differ."])
bg=[f for f in F("mw_Bluegrass_0.geojson")]
mixed("bluegrass",bg,["bg"],"FracTracker's map gives the new pipe from Mercer County, Pennsylvania to Breckinridge County, Kentucky.",[[-86.48,37.80],P("KY","Hopkinsville") if ("KY","Hopkinsville") in PL else [-87.49,36.87],P("MS","Greenville"),P("LA","Lake Charles")],["Breckinridge County, Kentucky","Lake Charles, Louisiana, by way of Hopkinsville and Greenville, Mississippi"],["The southern part was to be a converted Texas Gas pipeline. The sketch follows that line only roughly."])
# mixed
mixed("langley-siloam",o(1249655520,1249655521,1249673344,1249673345),[("OpenStreetMap, one piece","https://www.openstreetmap.org/way/1249655520","Open Database License (ODbL), credit OpenStreetMap contributors")],"OpenStreetMap way numbers used: 1249655520, 1249655521, 1249673344, 1249673345.",[[-82.59,38.37],P("KY","South Shore")],["the end of the mapped line","South Shore, Kentucky, next to the Siloam plant"],odbl=True)
cy=al("CYPRESS","KINDER"); mixed("cypress",cy,["rrc"],"The Texas state map gives the Texas part (operator Kinder Morgan Operating, system CYPRESS).",[end(cy,[-93.70,30.05]),P("LA","Sulphur")],["the state line","Sulphur, Louisiana"])
gc=al("GCPL12"); mixed("eastman-mont-belvieu-longview-propane",gc,["rrc"],"The Texas state map gives the part north to the Tyler area (operator Texas Eastman, subsystem GCPL12).",[end(gc,P("TX","Mont Belvieu")),P("TX","Mont Belvieu")],["the mapped line's south end","Mont Belvieu"])
wg=al("S505 TX NGL W TX"); mixed("west-texas-gateway",wg,["rrc"],"The Texas state map gives the part from Pegasus station east (operator Energy Transfer, subsystems starting with S505).",[end(wg,[-103.1,31.85]),P("TX","Kermit")],["the mapped line's west end","Kermit, Winkler County"])
# federal
ei("ascension",E(133),[133]); ei("bayou-ethane",E(114,115,116,118),[114,115,116,118]); MON=[feat({},[q[:2] for q in f["geometry"]["coordinates"]]) for n in "ab" for f in F(f"monarch/{n}.geojson") if f["geometry"]["type"]=="LineString"]; MON=big(MON,1)
dump("ohio-valley-midstream",MON,["mon"],"high",WH+"Williams' own map of the Monarch Pipeline, dated January 2019.","The map is a PDF that carries map coordinates. The line labeled Monarch Pipeline LLC was read straight from the file.",["The map shows the line from the Oak Grove plant past the Moundsville plant to the plant at Scio."],["The map has the word Confidential in its header, although Williams posts it on its public website."])
ei("oak-grove-houston-ethane",E(101,102),[101,102]); ei("majorsville-hopedale",E(107),[107])
# sketches
nr=lambda fs,p:min((list(q[:2]) for f in fs for c in parts(f["geometry"]) for q in c),key=lambda q:D(q,p))
sk("stateline-sidney",[[-103.94,48.23],[-104.18,47.67]],["the Stateline gas plants, Williams County, North Dakota","Riverview, near Sidney, Montana"],["The state permit application says 13 of the 53 miles are in Williams County."])
sk("berne-natrium",[[-81.13,39.71],[-80.86,39.76]],["the Berne gas plant, Monroe County, Ohio","the Natrium plant, Marshall County, West Virginia"])
sk("hickory-bend-kensington",[P("OH","New Middletown"),[-80.93,40.74]],["New Middletown","Kensington, Columbiana County"])
sk("wilprise",[[-90.42,30.06],[-90.80,30.17]],["the end of the Tri-States line near Kenner","Sorrento"])
sk("mbtc",[P("TX","Mont Belvieu"),[-94.80,29.70],[-94.83,29.50],P("TX","Texas City")],["Mont Belvieu","Trinity Bay","Galveston Bay","Texas City"],["The company fact sheet says the line runs south through Trinity and Galveston Bays."])
cw=P("CO","Cheyenne Wells"); sk("ladder-creek",[cw,nr(W,cw)],["Cheyenne Wells, Colorado","the nearest point on the mapped Wattenberg line"],["No source says where the two lines meet."])
sk("cochin-marcellus-lateral",[P("WV","Moundsville"),P("OH","Mount Vernon"),P("OH","Wauseon")],["Moundsville, Marshall County","Mount Vernon, Knox County","Wauseon, Fulton County"])
KY=[P("KY","Campbellsville"),P("TN","Portland")]
sk("marcellus-ethane",[[-80.21,40.25],P("OH","Caldwell"),P("KY","Greenup"),*KY,P("MS","Columbus"),P("MS","Purvis"),P("LA","Baton Rouge")],["Houston, Pennsylvania","Caldwell, Ohio","Greenup and Campbellsville, Kentucky","Portland, Tennessee","Columbus and Purvis, Mississippi","Baton Rouge"],["The plan followed the Texas Eastern and Tennessee Gas Pipeline routes. These towns are close to them."])
sk("utica-marcellus-texas",[P("OH","Lisbon"),P("OH","Cambridge"),P("KY","Greenup"),*KY,P("TN","Middleton"),P("MS","Batesville"),P("MS","Greenville"),P("LA","Monroe"),P("LA","Natchitoches"),P("TX","Mont Belvieu")],["Lisbon and Cambridge, Ohio","Greenup and Campbellsville, Kentucky","Portland and Middleton, Tennessee","Batesville and Greenville, Mississippi","Monroe and Natchitoches, Louisiana","Mont Belvieu"],["The plan converted part of the Tennessee Gas Pipeline as far as Natchitoches Parish. These towns are close to that line."])
sk("union",[P("PA","Pittsburgh"),[-82.45,42.89]],["Pittsburgh","Corunna, Ontario"],countries=["united states","canada"])
# thunder creek handled from the federal Powder River line
mixed("thunder-creek",prn,["eia"],"The federal map gives the part north from near Douglas (record 83, Powder River). Thunder Creek leased 86 miles of Phillips 66 pipe, and this is the Phillips 66 line.",[[-105.41,43.61],P("WY","Gillette")],["the north end of that line","Gillette"],["A federal safety order describes 6-inch and 8-inch lines between Gillette and Douglas, Wyoming.","The federal map is simplified and can be miles off."],["The connections to the 50 Buttes plant and to Well Draw are not shown."])
print("missing:",[k for k in C if k not in done])
