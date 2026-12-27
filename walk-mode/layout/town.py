# 街の配置を組み立てて、設計の決まりを守れているか検査する。python3 town.py
from similarity import *
import random
random.seed(1)
BY=C.defaultdict(list)
for i,d in enumerate(D): BY[d['group_id']].append(i)
CS=[{(x['code']) for k in cs(d) for x in L.get(d['group_id']+'/'+k,[])}|{d['group_id']+'/'+k for k in cs(d)} for d in D]
def jac(a,b): return len(CS[a]&CS[b])/(len(CS[a]|CS[b]) or 1)
def seq(ids):   # 学ぶ内容の近い順（最近傍+2-opt）
    best=None
    for s in ids:
        r=[s];rest=set(ids)-{s}
        while rest: n=max(sorted(rest),key=lambda x:jac(r[-1],x)); r.append(n);rest.remove(n)
        sc=sum(jac(a,b) for a,b in zip(r,r[1:]))
        if best is None or sc>best[0]: best=(sc,r)
    r=best[1]; imp=True
    while imp:
        imp=False
        for i in range(1,len(r)-1):
            for j in range(i+1,len(r)):
                a=jac(r[i-1],r[i])+(jac(r[j],r[j+1]) if j+1<len(r) else 0)
                b=jac(r[i-1],r[j])+(jac(r[i],r[j+1]) if j+1<len(r) else 0)
                if b>a+1e-9: r[i:j+1]=r[i:j+1][::-1]; imp=True
    return r
ORD={g:seq(BY[g]) for g in BY}
def part(g,k,n):
    o=ORD[g]; h=(len(o)+n-1)//n; h+=h%2; return o[k*h:(k+1)*h] if k<n-1 else o[k*h:]
path={}      # cell -> kind
shops={}     # cell -> (dept idx, facing)
streets=[]
def P(x,y,k='street'):
    assert (x,y) not in shops,(x,y,'path on shop'); 
    if path.get((x,y)) in (None,'street') or k in('stairs',): path[x,y]=k
def shop(x,y,i,f): 
    assert (x,y) not in shops and (x,y) not in path,(x,y,path.get((x,y)),D[i]['department']); shops[x,y]=(i,f)
PK=6
def rows(segs,extra):  # 行ごとに [左,右] か None(ひと息つく場所)
    out=[];run=0
    for si,ids in enumerate(segs):
        q=list(ids)
        if si and len(out)+1 not in extra: out.append(None);run=0
        while q:
            if run>=PK or len(out)+1 in extra: out.append(None);run=0;continue
            out.append((q.pop(0),q.pop(0) if q else None));run+=1
    return out
ALLEY=[]     # 裏道が抜ける通り: (界隈, x, 手前の行のy, 奥の行のy, 分野)
def district(name,x0,y0,dr,sts,al):
    # al, al+1 行目は裏道のためのひと息つく場所。裏道は手前の行から入り、奥の行へずれて出る
    n=len(sts); ex=[{al,al+1} for _ in sts]
    for _ in range(12):
        E=[len(rows([s for _,s in st],ex[i]))+1 for i,st in enumerate(sts)]
        new=[{al,al+1} for _ in sts]
        for i in range(n-1):
            r=min(E[i],E[i+1]); j=i if E[i]>E[i+1] else i+1
            if E[i]!=E[i+1]: new[j].add(r)
        if new==ex: break
        ex=new
    R=[rows([s for _,s in st],ex[i]) for i,st in enumerate(sts)]; E=[len(r)+1 for r in R]
    for i,st in enumerate(sts):
        x=x0+2+4*i
        for k,r in enumerate(R[i],1):
            y=y0+dr*k
            P(x,y,'street' if r else 'pocket')
            if r:
                for s,dx,f in((r[0],-1,'E'),(r[1],1,'W')):
                    if s is not None: shop(x+dx,y,s,f)
        P(x,y0+dr*E[i],'end')
        ALLEY.append((name,x,y0+dr*al,y0+dr*(al+1),st))
        streets.append(dict(name=' → '.join(a for a,_ in st),district=name,x=x,y=y0,dir=dr,len=E[i],inner=False))
    for i in range(n-1):
        r=min(E[i],E[i+1]); x=x0+2+4*i
        for dx in (1,2,3): P(x+dx,y0+dr*r,'lane')
def inner(name,x,yt,yb,segs,gaps=()):
    # 上の回遊路から下の回遊路まで抜ける橋渡しの通り
    R=[];ex={yt-g for g in gaps}
    R=rows([s for _,s in segs],ex); H=yt-yb-1; assert len(R)<=H,(name,len(R),H)
    pad=H-len(R); R=R+[None]*pad
    if pad>1: R=[None]*(pad//2)+R[:H-pad//2] if not gaps else R
    for k,r in enumerate(R,1):
        y=yt-k;P(x,y,'street' if r else 'pocket')
        if r:
            for s,dx,f in((r[0],-1,'E'),(r[1],1,'W')):
                if s is not None: shop(x+dx,y,s,f)
    streets.append(dict(name=' → '.join(a for a,_ in segs),district=name,x=x,y=yt,dir=-1,len=H,inner=True))
G=lambda *g:[(N[a],ORD[a]) for a in g]
def half(g,k,n=2): return [(N[g]+' '+'一二三'[k]+'丁目',part(g,k,n))]
XL,XM,XR=0,20,40
TL,TM,TR=7,9,8; BL,BM,BR=-6,-7,-6
# 回遊路
def hp(x1,x2,y): 
    for x in range(x1,x2+1): P(x,y,'prom')
def vp(x,y1,y2):
    for y in range(min(y1,y2),max(y1,y2)+1): P(x,y,'prom')
eL,eR=0,60
# 内側の橋渡し
hp(eL,18,TL);vp(18,TL,TM);hp(18,39,TM);vp(39,TM,TR);hp(39,eR,TR)
hp(eL,18,BL);vp(18,BL,BM);hp(18,40,BM);vp(40,BM,BR);hp(40,eR,BR)
vp(eL,BL,TL);vp(eR,BR,TR)
def square(x,y,s,w=4,h=3):
    for a in range(w):
        for b in range(h): P(x+a,y+s*b,'square')
square(7,TL,-1);square(7,BL,1);square(27,TM,-1);square(27,BM,1,4,2);square(48,TR,-1);square(48,BR,1)
# 広場 6x4
FX,FY=26,-1
for a in range(6):
    for b in range(4): P(FX+a,FY+b,'forum')
opens={(28,3):'N',(29,-2):'S',(25,0):'W',(32,1):'E'}
for y in range(3,TM-2): P(28,y,'street')
for y in range(BM+2,-1): P(29,y,'street')
for x in range(21,26): P(x,0,'street')
for x in range(32,37): P(x,1,'street')
ring=[(FX+a,3,'S') for a in range(6)]+[(32,b,'W') for b in(2,1,0,-1)]+[(FX+a,-2,'N') for a in range(5,-1,-1)]+[(25,b,'E') for b in(-1,0,1,2)]
ring=[r for r in ring if r[:2] not in path]; assert len(ring)==16,len(ring)
tower=ring.pop(8)
for (x,y,f),i in zip(ring,ORD['liberal-arts-interdisciplinary']): shop(x,y,i,f)
streets.append(dict(name=N['liberal-arts-interdisciplinary'],district='中央広場',x=FX,y=FY,dir=0,len=0,inner=True))
inner('橋',3,TL,BL,G('sociology-media'),gaps=(2,-1))
inner('橋',16,TL,BL,G('politics-ir'))
inner('橋',20,TM,BM,G('sports-health','nursing-health'),gaps=(0,))
inner('橋',37,TM,BM,G('environment','tourism'),gaps=(1,))
inner('橋',43,TR,BR,G('mathematics'),gaps=(1,-2))
inner('橋',55,TR,BR,G('electrical-electronic'),gaps=(1,-2))
district('ことばと歴史',0,TL,1,[G('history-geography','philosophy-religion'),G('humanities-general'),G('foreign-languages'),G('cultural-studies','japanese')],6)
district('人と表現',20,TM,1,[G('psychology','home-economics'),half('education',0),half('education',1),G('arts')],6)
district('計算とものづくり',40,TR,1,[half('information-computer',0),half('information-computer',1),G('data-science','systems-management-eng'),G('mechanical-aerospace'),G('architecture-civil')],4)
district('社会のしくみ',0,BL,-1,[G('business'),G('economics'),G('policy-interdisciplinary-social','welfare-community'),G('law')],6)
district('いのちと環境',20,BM,-1,[G('pharmacy','medicine','dentistry'),G('biology-life'),G('agriculture-food')],5)
# 駅前通り: 短く、いのちの区画の隣
for k in range(1,5): P(35,BM-k,'street')
station=(35,BM-4)
district('自然の法則',42,BR,-1,[half('physics-astronomy-earth',0),half('physics-astronomy-earth',1),G('chemistry'),G('applied-chemistry-materials')],7)
# ---- 裏道: 通りをひと息つく場所で横切り、となりの界隈まで抜ける
def lane_h(x1,x2,y):
    for x in range(min(x1,x2),max(x1,x2)+1): P(x,y,'alley')
def lane_v(x,y1,y2):
    for y in range(min(y1,y2),max(y1,y2)+1): P(x,y,'alley')
def link(x1,y1,x2,y2,jog=None):
    if y1==y2: lane_h(x1,x2,y1)
    else: lane_h(x1,jog,y1);lane_v(jog,y1,y2);lane_h(jog,x2,y2)
LINKS=[]
for names in(('ことばと歴史','人と表現','計算とものづくり'),('社会のしくみ','いのちと環境','自然の法則')):
    A=[a for n in names for a in ALLEY if a[0]==n]; out=0
    for i,(a,b) in enumerate(zip(A,A[1:])):
        ya=a[3-i%2]; yb=b[3-i%2]
        link(a[1]+1,ya,b[1]-1,yb,None if ya==yb else a[1]+4); LINKS.append(((a[1]+2,ya),a[4],b[4]))
sg=lambda *g:G(*g)
for x1,y1,x2,y2,j,a,b in((4,-1,15,-1,None,'sociology-media','politics-ir'),(17,-4,19,-4,None,'politics-ir','nursing-health'),(38,-1,42,1,40,'tourism','mathematics'),(44,-2,54,-2,None,'mathematics','electrical-electronic')):
    link(x1,y1,x2,y2,j); LINKS.append(((x1+1,y1),G(a),G(b)))
lane_h(1,2,2);lane_h(56,59,1)
T=json.load(open(R+'taxonomy/kakenhi_full_tree.json'))['nodes']; TN={v.get('code'):v['name'] for v in T.values() if v['level']==3}
G2=lambda k:N[k.split('/')[0]]
def shared(a,b):   # 裏道の両側の通りが共通して学ぶ小区分（例としてそれぞれの概念を1つ）
    ga,gb=[set(D[ids[0]]['group_id'] for _,ids in q) for q in(a,b)]; out=[]
    if ga&gb: return ga&gb,gb,out
    for c_ in TN:
        p=[k for k in L if k.split('/')[0] in ga and c_ in [z['code'] for z in L[k]]]; q=[k for k in L if k.split('/')[0] in gb and c_ in [z['code'] for z in L[k]]]
        if p and q: out.append((min(sum(v[k.split('/')[0]][c_] for k in p),sum(v[k.split('/')[0]][c_] for k in q)),c_,p[0],q[0]))
    lb=lambda k:c['glossary'][k.split('/')[0]][k.split('/')[1]]['label']
    return ga,gb,[(TN[c_],G2(p),lb(p),G2(q),lb(q)) for _,c_,p,q in sorted(out,reverse=True)]
SIGNS=[(cell,*shared(a,b)) for cell,a,b in LINKS]
# ---- 検査
def nb(c): return [(c[0]+a,c[1]+b) for a,b in((1,0),(-1,0),(0,1),(0,-1)) if (c[0]+a,c[1]+b) in path]
def bfs(src):
    d={s:0 for s in src};q=C.deque(src)
    while q:
        c=q.popleft()
        for n in nb(c):
            if n not in d:d[n]=d[c]+1;q.append(n)
    return d
ids=[s[0] for s in shops.values()]
open_=('forum','square')
cross=[c for c in path if len(nb(c))==4 and path[c] not in open_ and not any(path[n] in open_ for n in nb(c))]
dead=[c for c in path if len(nb(c))==1 ]
pr=[c for c,k in path.items() if k in('prom','square')]
dp=bfs(pr); d0=bfs([(28,1)])
def run(c,dx,dy):
    n=0
    while (c[0]+dx,c[1]+dy) in path: c=(c[0]+dx,c[1]+dy);n+=1
    return n
sight=max((run(c,*v),c,v) for c in path for v in((1,0),(0,1)))
# 何もない区間: 店だけが続く直進の最長
def ev(c): return path[c]!='street' and path[c]!='prom' or len(nb(c))>2 or (len(nb(c))==2 and nb(c)[0][0]!=nb(c)[1][0] and nb(c)[0][1]!=nb(c)[1][1])
mx=0
for v in((1,0),(0,1)):
    for c in path:
        n=0;q=c
        while q in path and not ev(q): n+=1;q=(q[0]+v[0],q[1]+v[1])
        if n>mx: mx=n;mc=(c,v)
adj=[jac(a,b) for g in ORD for a,b in zip(ORD[g],ORD[g][1:])]
rnd=[jac(*random.sample(ORD[g],2)) for g in ORD if len(ORD[g])>1 for _ in range(200)]
frontok=all((x+{'E':1,'W':-1}.get(f,0),y+{'N':1,'S':-1}.get(f,0)) in path for (x,y),(i,f) in shops.items())
xs=[c[0] for c in list(path)+list(shops)];ys=[c[1] for c in list(path)+list(shops)]
for c in dead:
    if c!=station : path[c]='stairs'
print(mc);print(dict(shops=len(ids),uniq=len(set(ids)),connected=len(bfs([(28,1)]))==len(path),front=frontok,cross4=len(cross),cross=cross,dead=dead,
 max_to_prom=max(dp.values()),max_from_forum=max(d0.values()),longest_sight=sight,max_uneventful=mx,W=max(xs)-min(xs)+1,H=max(ys)-min(ys)+1,
 adj=round(sum(adj)/len(adj),3),rnd=round(sum(rnd)/len(rnd),3),bridge=sum(len(BY[g]) for g in 'sociology-media politics-ir sports-health nursing-health environment tourism mathematics electrical-electronic'.split())))

if __name__=='__main__':
    for s_ in SIGNS: print(s_)
