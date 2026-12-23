import geopandas as gpd,json,sys
K=sys.argv[1]; g=gpd.read_file("zip://cen/st.zip").set_index("STUSPS").geometry
V=lambda s:[q[:2] for p in getattr(g[s],"geoms",[g[s]]) for q in p.exterior.coords]
f=1920/1867
C=[("WY NE CO corner","CO",(-104.053,41.0),(456.3,297.9)),("Colorado northeast corner","CO",(-102.051,41.002),(710.1,268.3)),("CO NE KS corner","CO",(-102.051,40.003),(736.8,433.1)),("CO KS OK corner","KS",(-102.042,36.993),(788*f,922*f)),("CO NM OK corner","CO",(-103.002,37.0),(661*f,943*f)),("NM TX OK corner","OK",(-103.002,36.5),(672*f,1023*f)),("Oklahoma panhandle southeast corner","OK",(-100.0,36.5),(1067*f,969*f)),("KS MO OK corner","KS",(-94.618,36.998),(1750*f,748*f)),("AR MO OK corner","OK",(-94.618,36.5),(1769*f,827*f))]
out=[]
for n,s,p,px in C:
    q=min(V(s),key=lambda q:(q[0]-p[0])**2+(q[1]-p[1])**2); print(n,q); assert abs(q[0]-p[0])+abs(q[1]-p[1])<.03
    out.append({"px":list(px),"lonlat":list(q),"name":n,"source_ref":"U.S. Census Bureau state boundary file, 2023, https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_state_500k.zip"})
json.dump(out,open(K+"/gcps.json","w"),indent=1)
r=[[334.5,117.0],[364.7,140.7],[371.3,156.3],[384.0,174.6],[386.6,204.6],[403.3,334.1],[413.3,342.0],[421.5,360.5],[510.1,440.8],[521.4,503.6],[721.0,573.8],[839.3,601.9],[975.2,657.9],[1275.9,739.6],[1470.1,889.8],[1480.7,911.9],[1506.8,927.5],[1563.6,979.6]]
json.dump({"image":"Liberty-Bridge-Project-Map2.pdf","polylines":[r],"notes":"Exact vertices of the route line drawn in the PDF, in PDF points. Not picked by eye."},open(K+"/trace.json","w"),indent=1)
