# 地下街の屋台。学び（概念）を内容で束ね、強みの4つの群に分けて、強みを共有する束どうしが隣り合うように並べる
# python3 walk-mode/layout/bundles.py → under-layout.json。under.py（地図の絵）と試作が読む
import json, math, pathlib, re
from collections import defaultdict
import numpy as np
from under_groups import D, S, C, M, G, NAME, n
H=pathlib.Path(__file__).resolve().parent
# 名前と、入れる科研費の小区分（先頭一致、長い方を優先）。小区分のない学びは履修の形式なので入れない
B=[('哲学・宗教・思想','0101 0102 0103 0104 0108'),('美術と表現','01'),('文学','0201 0202 0203 0204 0205'),('ことばと外国語','02'),('歴史と考古学','03'),('地理・民俗・文化人類学','04'),
('法律','05'),('政治と国際関係','06'),('経済と金融','07'),('経営とマーケティング','0708 0709 0710'),('社会とメディア','08'),('福祉と暮らし','0802 0803'),('教育と学校','09'),('心理','10'),
('数学','11 12'),('物理と宇宙','13 14 15 16 29 30'),('地球の科学','17'),('機械と乗り物','18 19 20 24'),('電気と電子','21'),('建築とまちづくり','22 23'),('安全と最適化','25'),('材料とエネルギー','26 27 28 31 35 36'),
('化学','32 33 34'),('生命のしくみ','37 43 44'),('食品と微生物','38'),('植物・動物・海と森','39 40 42'),('食と農の経済','41'),('生きものの多様性','45'),('薬','47'),('からだと病気','48 49 50 57'),('脳と認知','46 51 9003'),
('看護と医療の現場','52 53 54 55 56 58'),('スポーツと健康','59'),('コンピュータと情報','60'),('統計とデータ','6003 6002'),('人工知能とメディア技術','61 62'),('環境','63 64'),('世界の地域と観光','80'),('デザイン','9001'),('図書館と情報整理','9002'),('医療の機器と技術','901')]
pre={p:i for i,(_,ps) in enumerate(B) for p in ps.split()}
def bundle(c):
    if not c[2]: return None
    k=c[2][0]; return next((pre[k[:l]] for l in(5,4,3,2) if k[:l] in pre),None)
mem=defaultdict(list)
for i,c in enumerate(C):
    b=bundle(c)
    if b is None: assert not c[2],(c[0],c[2]); continue
    if not re.search('必修$|ゼミ|卒業|選ぶ$',c[0]): mem[b].append(i)
nb=len(B); P=np.array([M[mem[b]].mean(0) for b in range(nb)]); base=M[sum(mem.values(),[])].mean(0)
L=(P*20+base*4)/(24*base)           # その束に、その強みがふつうの何倍付くか（少数の束は1倍へ寄せる）
zone=np.array([next(z for z,g in enumerate(G) if i in g) for i in range(n)])
aff=np.array([[P[b][zone==z].sum()/base[zone==z].sum() for z in range(4)] for b in range(nb)])
COLS,ROWS=4,3; CAP=COLS*ROWS
# 群への割り当て: いちばん偏りの大きい群へ。1つの群は12軒まで
hall=[-1]*nb
for b in sorted(range(nb),key=lambda b:-np.ptp(np.sort(aff[b])[-2:])):
    hall[b]=next(int(z) for z in np.argsort(-aff[b]) if hall.count(z)<CAP)
V=np.log(np.maximum(L,.25)); V=V/np.linalg.norm(V,axis=1,keepdims=True); sim=V@V.T
Z=np.array([[np.mean([sim[a,b] for a in range(nb) for b in range(nb) if hall[a]==x and hall[b]==y]) for y in range(4)] for x in range(4)])
# 群を2×2に置く。似た群どうしを辺で接する位置に
import itertools
quad=max(itertools.permutations(range(4)),key=lambda p:Z[p[0],p[1]]+Z[p[2],p[3]]+Z[p[0],p[2]]+Z[p[1],p[3]]); quad=list(quad)
if quad.index(0)%2: quad=[quad[1],quad[0],quad[3],quad[2]]
if quad.index(0)>1: quad=quad[2:]+quad[:2]
W,Hh=COLS*2,ROWS*2; cell=lambda q:[(x+q%2*COLS,y+q//2*ROWS) for y in range(ROWS) for x in range(COLS)]
g=np.random.default_rng(1); best=(-1e9,None)
nbr=[((x,y),(x+a,y+b)) for x in range(W) for y in range(Hh) for a,b in((1,0),(0,1)) if x+a<W and y+b<Hh]
def run():
    at={}
    for q in range(4):
        c=cell(q); l=[b for b in range(nb) if hall[b]==quad[q]]+[None]*(CAP-hall.count(quad[q])); g.shuffle(l); at.update(zip(c,l))
    adj=defaultdict(list)
    for a,b in nbr: w=1 if (a[0]//COLS,a[1]//ROWS)==(b[0]//COLS,b[1]//ROWS) else .5; adj[a].append((b,w)); adj[b].append((a,w))
    e=lambda c:sum(w*sim[at[c],at[d]] for d,w in adj[c] if at[d] is not None) if at[c] is not None else 0
    for k in range(16000):
        t=.5*(1-k/16000)**2+.004; c=cell(int(g.integers(4))); i,j=g.choice(CAP,2,replace=False); a,b=c[i],c[j]; o=e(a)+e(b); at[a],at[b]=at[b],at[a]; d=e(a)+e(b)-o
        if d<0 and g.random()>math.exp(d/t): at[a],at[b]=at[b],at[a]
    return sum(w*sim[at[a],at[b]] for a in adj for b,w in adj[a] if at[a] is not None and at[b] is not None)/2,dict(at)
for _ in range(6):
    r=run()
    if r[0]>best[0]: best=r
at=best[1]; pos={b:c for c,b in at.items() if b is not None}
def shared(a,b):  # 2つの束がどちらもふつうより多く持つ強み
    v=np.minimum(L[a],L[b])*np.minimum(P[a],P[b])**.35; v[np.minimum(L[a],L[b])<1.08]=0; t=int(np.argmax(v)); return t if v[t]>0 else None
links=[[at[a],at[b],shared(at[a],at[b])] for a,b in nbr if at[a] is not None and at[b] is not None]; links=[l for l in links if l[2] is not None]
cnt=np.zeros(len(C),int)
for s in D['shops']:
    for c in set(s[7]+s[8]): cnt[c]+=1
def cards(b):    # 同じ名前の学びは1枚に。多くの学科にある順
    q=defaultdict(list)
    for i in mem[b]: q[re.sub(r'（.*?）','',C[i][0])].append(i)
    return sorted(([i for i in sorted(v,key=lambda i:-cnt[i])] for v in q.values()),key=lambda v:-sum(cnt[i] for i in v))
top=lambda b:[int(t) for t in np.argsort(-L[b]*P[b]**.35)[:3]]
out=dict(halls=[dict(name=NAME[z],strengths=G[z]) for z in range(4)],quad=quad,cols=COLS,rows=ROWS,stalls=[dict(name=B[b][0],hall=hall[b],at=pos[b],strengths=top(b),cards=cards(b)) for b in range(nb)],links=links)
json.dump(out,open(H/'under-layout.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':
    inn=[sim[at[a],at[b]] for a,b in nbr if at[a] is not None and at[b] is not None and hall[at[a]]==hall[at[b]]]; al=[sim[a,b] for a in range(nb) for b in range(a) if hall[a]==hall[b]]
    print('屋台',nb,'軒',[hall.count(z) for z in range(4)],'似かた 隣',round(np.mean(inn),2),'同じ群の平均',round(np.mean(al),2),'全体',round(np.mean(sim[np.triu_indices(nb,1)]),2),'道の強み',len(links),'/',len(nbr))
    for q in range(4):
        print('■',NAME[quad[q]])
        for y in range(ROWS): print('  ',' | '.join((lambda b:'—' if b is None else f"{B[b][0]}({len(cards(b))}) {'・'.join(S[t] for t in top(b))}")(at[x+q%2*COLS,y+q//2*ROWS]) for x in range(COLS)))
