"""Texas Railroad Commission pipeline layer 13: refined products lines in service, length by operator/system/subsystem.
Writes work/rrc_products.jsonl (raw attributes + length in miles + ends) and rrc_systems.csv."""
import requests, json, os, csv, collections, math, time
D=os.path.dirname(os.path.abspath(__file__))
B='https://gis.rrc.texas.gov/server/rest/services/rrc_public/RRC_Public_Viewer_Srvs/MapServer/13/query'
W="COMMODITY_DESCRIPTION IN ('REFINED PRODUCTS','REFINED LIQUID PRODUCT','PRODUCT') AND STATUS='In Service'"
F='OBJECTID,OPERATOR,COMMODITY_DESCRIPTION,SYSTEM_NAME,SUBSYSTEM_NAME,DIAMETER,T4PERMIT,T4PERMIT_MILES,INTERSTATE,SYSTEM_TYPE,COUNTY_FIPS'
def hav(a,b):
    la,lb=math.radians(a[1]),math.radians(b[1]); d=math.radians(b[0]-a[0])
    h=math.sin((lb-la)/2)**2+math.cos(la)*math.cos(lb)*math.sin(d/2)**2
    return 3958.8*2*math.asin(math.sqrt(h))
ids=requests.get(B,params=dict(where=W,returnIdsOnly='true',f='json'),timeout=120).json()['objectIds']; ids.sort()
print(len(ids),'ids')
rows=[]
for i in range(0,len(ids),400):
    ch=ids[i:i+400]
    for t in range(5):
        try:
            r=requests.post(B,data=dict(objectIds=','.join(map(str,ch)),outFields=F,outSR=4326,geometryPrecision=5,f='json'),timeout=120).json(); fs=r['features']; break
        except Exception as e: time.sleep(5)
    else: raise SystemExit(f'failed at {i}')
    for f in fs:
        a={k:(v.strip() if isinstance(v,str) else v) for k,v in f['attributes'].items()}
        ps=(f.get('geometry') or {}).get('paths',[])
        a['mi']=sum(hav(p[j],p[j+1]) for p in ps for j in range(len(p)-1))
        pts=[q for p in ps for q in p]
        a['bbox']=[min(q[0] for q in pts),min(q[1] for q in pts),max(q[0] for q in pts),max(q[1] for q in pts)] if pts else None
        rows.append(a)
assert len(rows)==len(ids),(len(rows),len(ids))
with open(f'{D}/work/rrc_products.jsonl','w') as o:
    for a in rows:o.write(json.dumps(a)+'\n')
