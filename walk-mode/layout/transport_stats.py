# スキップタイルと気球の行き先の数を数える
from town import *
import statistics as st
U=[d['university'] for d in D]; us=sorted(set(U)); G_=[d['group_id'] for d in D]
pos={i:c for c,(i,f) in shops.items()}
same=[];hop=[];q=[];dist=[]
for i in range(len(D)):
    s={U[j] for j in BY[G_[i]]}-{U[i]}; same.append(len(s))
    n=0
    for u in us:
        if u==U[i]: continue
        j=max((j for j in range(len(D)) if U[j]==u),key=lambda j:(jac(i,j),-j)); v=jac(i,j)
        if v>0:n+=1; q.append((G_[j]==G_[i],v)); dist.append(abs(pos[i][0]-pos[j][0])+abs(pos[i][1]-pos[j][1]))
    hop.append(n)
print('same group other univ: median',st.median(same),'min',min(same),'max',max(same),'zero',sum(s==0 for s in same))
print('any shared: median',st.median(hop),'min',min(hop),'all25',sum(h==25 for h in hop)/len(hop))
print('landed same field',sum(a for a,_ in q)/len(q),'median dist',st.median(dist))
# kaken
T=json.load(open(R+'taxonomy/kakenhi_full_tree.json')); print(type(T),list(T)[:9]); 
for k,v in T.items(): print(k,str(v)[:350])
sg=C.defaultdict(set); sd=C.defaultdict(set)
for i,d in enumerate(D):
    for k in cs(d):
        for x in L.get(d['group_id']+'/'+k,[]): sg[x['code']].add(G_[i]); sd[x['code']].add(i)
rch=[];
for i in range(len(D)):
    cc={x['code'] for k in cs(D[i]) for x in L.get(G_[i]+'/'+k,[])}
    rch.append(len(set().union(*[sg[c] for c in cc])-{G_[i]}) if cc else 0)
print('small used',len(sg),'multi',sum(len(x)>1 for x in sg.values()),'other fields reachable via small: median',st.median(rch),'zero',sum(r==0 for r in rch))
