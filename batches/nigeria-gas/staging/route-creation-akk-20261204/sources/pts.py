from pyproj import Transformer
t=Transformer.from_crs(32632,4326,always_xy=True)
raw="""road Ajaokuta-Okene 242246 828345
road Kaduna-Zaria 332453 1175049
road Kaduna-Zaria 347515 1201483
road Zaria-Kano 357719 1229411
road Zaria-Kano 360821 1231853
road Zaria-Kano 362804 1233346
road Zaria-Kano 393408 1256260
road Zaria-Kano 437115 1295973
road Zaria-Kano 446119 1308025
rail before-Kaduna-River 319467 1142510
rail Zaria 349068 1206702
rail Zaria 358776 1230591
rail towards-Kano 362838 1233343
pipe x 241166 836076
pipe x 238145 851484
pipe x 238141 854409
pipe x 241446 872452
pipe x 255760 898122
pipe x 257343 906669
pipe x 259102 908721
pipe x 266330 921776
pipe x 271132 926628
pipe x 273020 928809
pipe x 273760 931283
pipe x 272624 962164
pipe x 274393 973083
pipe x 273886 981826
pipe x 272916 991278
pipe x 284000 1038000
pipe x 287445 1061306
pipe x 288352 1064943
pipe x 292000 1078000
pipe x 296582 1105143
pipe x 297246 1107326
pipe x 308187 1128450
pipe x 310000 1130000
river Oguro 240771 835530
river Osara 238360 864824
river Niger 273079 984745
river Gurara 280556 1023000
river Kaiza 292574 1080946
river Kaduna 315452 1161424
river Tiga 432319 1287457
power x 292447 1079946
power x 295872 1097870
power x 301252 1115861
power x 320460 1108803
power x 419448 1275794"""
import json
out=[]
for l in raw.splitlines():
    k,n,e,nn=l.split(); lon,lat=t.transform(float(e),float(nn)); out.append(dict(kind=k,name=n,E=int(e),N=int(nn),lon=round(lon,5),lat=round(lat,5)))
json.dump(out,open('eia_points.json','w'),indent=1)
for o in sorted(out,key=lambda o:o['N']): print(o)
