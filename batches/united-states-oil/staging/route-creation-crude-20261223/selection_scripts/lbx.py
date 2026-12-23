import re,json
s=open("lbdl/m.svg").read()
def pts(d,m):
    out=[];cur=[]
    for op,a in re.findall(r"([MLCZ])([^MLCZ]*)",d):
        n=[float(x) for x in a.split()]
        if op=="M":
            if cur: out.append(cur)
            cur=[n[:2]]
        elif op=="L": cur.append(n)
        elif op=="C": cur.append(n[-2:])
    out.append(cur)
    if m:
        A=[float(x) for x in re.split("[ ,]+",m)]; out=[[[A[0]*x+A[2]*y+A[4],A[1]*x+A[3]*y+A[5]] for x,y in c] for c in out]
    return out
for a in re.findall(r"<path ([^>]*)>",s):
    if 'stroke-width="7.891"' in a or 'stroke-width="3.946"' in a:
        d=re.search(r'(?:^| )d="([^"]*)"',a).group(1); m=re.search(r'transform="matrix\(([^)]*)\)',a)
        for c in pts(d,m and m.group(1)): print("ROUTE" if "7.891" in a else "state",[[round(x,1),round(y,1)] for x,y in c])
