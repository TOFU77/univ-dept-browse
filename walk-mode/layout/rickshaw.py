# 人力車で1大学の全店を回る道のりを計算する
from town import *
off={'E':(1,0),'W':(-1,0),'N':(0,1),'S':(0,-1)}
us=C.defaultdict(list)
for (x,y),(i,f) in shops.items(): us[D[i]['university_name']].append(((x+off[f][0],y+off[f][1]),i))
res=[]
for u,l in us.items():
    pts=sorted({p for p,_ in l}); B={p:bfs([p]) for p in pts+[station]}
    r=[station];rest=set(pts)
    while rest: n=min(sorted(rest),key=lambda p:B[r[-1]][p]);r.append(n);rest.remove(n)
    imp=True
    while imp:
        imp=False
        for i in range(1,len(r)-1):
            for j in range(i+1,len(r)):
                a=B[r[i-1]][r[i]]+(B[r[j]][r[j+1]] if j+1<len(r) else 0);b=B[r[i-1]][r[j]]+(B[r[i]][r[j+1]] if j+1<len(r) else 0)
                if b<a: r[i:j+1]=r[i:j+1][::-1];imp=True
    res.append((sum(B[a][b] for a,b in zip(r,r[1:])),len(l),len({D[i]['group_id'] for _,i in l}),u))
for r in sorted(res): print(r)
