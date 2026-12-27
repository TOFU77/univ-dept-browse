# 強み28個を、同じ学びに一緒に付きやすいものどうしで4つの群に分ける。bundles.py と under.py が使う
# python3 walk-mode/layout/under_groups.py → 検査結果
import json, pathlib
import numpy as np
W=pathlib.Path(__file__).resolve().parents[1]
D=json.load(open(W/'prototype'/'walk-data.json'))
ids=[s[0] for s in D['strengths']]; S=[s[1] for s in D['strengths']]; C=D['concepts']; n=len(S)
M=np.array([[t in c[4] for t in range(n)] for c in C],float); k=M.sum(0); co=M.T@M; np.fill_diagonal(co,0)
lift=co*len(C)/np.outer(k,k); field=[set() for _ in S]
for s in D['shops']:
    for c in s[7]+s[8]:
        for t in C[c][4]: field[t].add(s[6])
r=co.sum(1); m=r.sum(); B=co-np.outer(r,r)/m
def q(l): l=np.array(l); return (B*(l[:,None]==l)).sum()/m
best=(-1,None)
for seed in range(60):   # モジュラリティを上げる局所移動
    g=np.random.default_rng(seed); l=list(g.integers(0,8,n)); go=True
    while go:
        go=False
        for i in g.permutation(n):
            v=[sum(B[i,j] for j in range(n) if j!=i and l[j]==c) for c in range(8)]; c=int(np.argmax(v))
            if v[c]>v[l[i]]+1e-9: l[i]=c; go=True
    if q(l)>best[0]: best=(q(l),l)
Q,l=best; at={s:i for i,s in enumerate(S)}
# 左から右へ、つながりの強いまとまりを隣に置く。名前は中身を見て付けた
G=[[at[x] for x in S if l[at[x]]==l[at[a]]] for a in('気持ちに寄り添う','じっくり掘り下げる','数字で確かめる','全体を見渡す')]
NAME=['人と関わる','掘り下げて表す','確かめて解く','見渡して組み立てる']; COL=['#e06767','#bd46b7','#79bee0','#a7d950']
assert sorted(sum(G,[]))==list(range(n)),'まとまりが変わった。名前と並びを見直す'
if __name__=='__main__':
    pairs=[(lift[i,j],l[i]==l[j]) for i in range(n) for j in range(i)]
    print('まとまり',len(set(l)),'個 モジュラリティ',round(Q,3),'一緒に付く度合い 内',round(np.mean([a for a,b in pairs if b]),2),'外',round(np.mean([a for a,b in pairs if not b]),2))
    for g,nm in zip(G,NAME): print(nm,[(S[i],int(k[i]),len(field[i])) for i in sorted(g,key=lambda i:-k[i])])
