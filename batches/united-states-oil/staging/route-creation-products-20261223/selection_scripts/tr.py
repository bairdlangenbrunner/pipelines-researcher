from plib import *
import networkx as nx, numpy as np, csv, math
from scipy.spatial import cKDTree
PL={}
for r in csv.reader(open(H+"../gis/gaz/2024_Gaz_place_national.txt",encoding="utf-8"),delimiter="\t"): PL[(r[0],r[3].rsplit(" ",1)[0])]=(r[-1].strip(),r[-2].strip())
def P(st,n): a=PL[(st,n)]; return [float(a[0]),float(a[1])]
D=lambda a,b:g.inv(a[0],a[1],b[0],b[1])[2]/1609.344
def trace(fs,A,B,gap=4,pen=4,quiet=0):
    """cheapest path from A to B along the pieces; returns the drawn pieces, gaps left open"""
    G=nx.Graph(); ends=[]
    for f in fs:
        for c in parts(f["geometry"]):
            k=[(round(q[0],5),round(q[1],5)) for q in c]
            for a,b in zip(k,k[1:]):
                if a!=b: G.add_edge(a,b,w=D(a,b),d=1)
            ends+=[k[0],k[-1]]
    N=list(G); m=math.cos(math.radians(N[0][1])); t=cKDTree([(x*m,y) for x,y in N])
    for e in set(ends):
        seen=set()
        for i in t.query_ball_point((e[0]*m,e[1]),gap/69):
            q=N[i]
            if q!=e and not G.has_edge(e,q): seen.add((D(e,q),q))
        for d,q in sorted(seen)[:25]: G.add_edge(e,q,w=d*pen+.05,d=0)
    near=lambda p:min(N,key=lambda q:D(p,q)); a,b=near(A),near(B)
    try: path=nx.shortest_path(G,a,b,weight="w")
    except nx.NetworkXNoPath: print("   NO PATH",D(A,a),D(B,b)); return []
    out=[];cur=[path[0]];br=[]
    for u,v in zip(path,path[1:]):
        if G[u][v]["d"]: cur.append(v)
        else:
            if len(cur)>1: out.append(cur)
            cur=[v]; br.append(round(D(u,v),1))
    if len(cur)>1: out.append(cur)
    r=[feat({"note":"cut from the mapped line between the end points named in the selection"},[list(q) for q in c]) for c in out]
    if not quiet: print("   trace %.1f mi, end offsets %.1f %.1f, gaps %s"%(sum(L(c) for c in out),D(A,a),D(B,b),[x for x in br if x>.3]))
    return r
