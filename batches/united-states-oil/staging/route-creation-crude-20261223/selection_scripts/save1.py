import json,sys
sys.path.insert(0,"<download folder>")
from conn import *
OUT="batches/united-states-oil/staging/route-creation-crude-20261223/source_geometry/"
RL="https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13"; RP="https://www.rrc.texas.gov/resource-center/research/gis-viewer/"
BL="https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/Oil_And_Natural_Gas_Pipelines_Gulf_2024Q4/FeatureServer/0"; BP="https://www.data.boem.gov/Mapping/Files/PipelinesArcGIS.html"
o="-oil-pipeline"
TX={"amdel":("amdel","medium"),"millennium":("millennium","high"),"paline":("paline","high"),"pearsall":("pearsall","high"),"wichita-mckee":("wichita-falls-to-mckee","high"),"wa-line":("wa-line","high"),"line-80":("line-80","high"),"mesa":("mesa","high"),"dixon":("dixon-to-mckee","high"),"three-rivers":("three-rivers-to-origin-station","high"),"pettus":("pettus-south","high"),"ringgold":("wichita-falls-to-ringgold","high"),"vex":("victoria-express","high"),"nettleton":("nettleton","high"),"mcmurrey":("mcmurrey","high"),"enercoast":("enercoast-texas","high"),"riobravo":("mcmullen-county-to-corpus-christi","medium")}
OF={"whale":[20556],"mattox":[19658],"na-kika":[13543],"perdido":[16102],"main-pass":[11015],"ursa":[11492],"mountaineer":[13782,16071,15948,18640],"whitecap":[1196],"marco-polo":[14003],"neptune":[15895],"allegheny":[11968],
"high-island":[20713,9412,20680,8006,19994,20677,20758,4882,20801,11038,10252,20692,20678,13923,6114,6504,11674,20679,11479,20706,9156,9473]}
SL={"perdido":"perdido-norte"}
FIT={"wa-line":["The state layer calls this Phillips 66 system WT10 and does not use the name WA Line. The match rests on its ends, its 12-inch pipe and its length."],
"line-80":["The state layer calls this Phillips 66 system WT80. The match rests on its ends and its length."],
"mcmurrey":["The length includes a second, parallel pipe of about 7 miles into the Tyler refinery."],
"high-island":["A 2008 federal report lists 29 segments in this system. 22 mapped segments stand for them. Several have been given new numbers since. Those with one clear match were matched on platform, pipe size and length.","Report: https://www.boem.gov/sites/default/files/boem-newsroom/Library/Publications/2008/2008-038.pdf (PDF page 29)"],
"mountaineer":["Four segments are included: the main line to Empire, the Devils Tower line, the Blind Faith extension and the Gulfstar extension."]}
OPEN={"amdel":["The state layer lists every piece as in service. The new row says idled.","The longest gap is between Midland and Garden City. The Midland piece is a 20-inch line, while the rest is 10-inch."],
"three-rivers":["This line follows the same path as part of the existing NuStar rows P2656 and P2657, South Texas Crude Oil Pipeline System. Please check that the new row does not count the same pipe twice."],
"riobravo":["The state layer files these pieces under the system name George West and does not use the name Rio Bravo. The match rests on the ends and the length.","The last 25 miles into Corpus Christi are 18-inch pipe. The rest is 10-inch and 12-inch."],
"high-island":["Four short segments in the 2008 list, about 13 miles in all, could not be matched to a mapped segment. They are left out.","Three more segments in the 2008 list, about 29 miles in all, are assumed to be part of segment 20713, which is 79 miles long now. That was not confirmed."]}
def dump(slug,fs,sel): 
    for f in fs:
        g_=f["geometry"]; 
    json.dump({"type":"FeatureCollection","selection":sel,"features":fs},open(OUT+slug+".geojson","w"))
for k,(s,acc) in TX.items():
    fs=SEL[k]; ops=sorted({P(f,"OPERATOR").title() for f in fs}); sy=sorted({P(f,"SYSTEM_NAME") for f in fs}); su=sorted({P(f,"SUBSYSTEM_NAME") for f in fs}-{""})
    dump(s+o,fs,{"source":"Texas Railroad Commission public pipeline map, crude oil layer","layer":RL,"saved":"2026-12-23","accuracy":acc,"refs":[RL,RP],"license":"Texas public record",
     "what":"This is a mapped route for the new row, taken from the state of Texas pipeline map.","selection":f"Pieces used: operator {', '.join(ops)}; system {', '.join(sy)}; "+(f"subsystem {', '.join(su)}." if len(su)<=4 else f"{len(su)} subsystems."),"fit":FIT.get(k,[]),"open":OPEN.get(k,[])})
for k,n in OF.items():
    fs=B(*n); assert len({int(float(P(f,'SEGMENT_NUM'))) for f in fs})==len(n),(k,len(fs))
    dump(SL.get(k,k)+o,fs,{"source":"Federal offshore pipeline map, Bureau of Ocean Energy Management, fourth quarter 2024 copy","layer":BL,"saved":"2026-12-23","accuracy":"medium" if k=="high-island" else "high","refs":[BL,BP],"license":"US federal public record",
     "what":"This is a mapped route for the new row, taken from the federal map of offshore pipelines.","selection":f"Segment number{'s' if len(n)>1 else ''} used: {', '.join(map(str,n))}.","fit":FIT.get(k,[]),"open":OPEN.get(k,[])})
