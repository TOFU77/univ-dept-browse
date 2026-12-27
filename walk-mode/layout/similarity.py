# 学ぶ内容の近さ（科研費の小区分の重なり）と、6つの界隈の分け方
import json,collections as C,math,itertools
import pathlib
HERE=pathlib.Path(__file__).resolve().parent
R=str(HERE.parents[1]/'docs'/'app-data')+'/'
c=json.load(open(R+'export/catalog.json'));L=json.load(open(R+'taxonomy/concept-kaken.json'))['links']
N={x['id']:x['name'] for x in json.load(open(R+'groups.json'))['groups']}
def cs(d): return set(sum([d['group_base'],d['features'],d['weak_features'],d['shared_with_some'],*[q['concepts'] for q in d['cross_features']]],[]))
D=c['departments']; v=C.defaultdict(C.Counter)
for d in D:
    for k in cs(d):
        for x in L.get(d['group_id']+'/'+k,[]): v[d['group_id']][x['code']]+=1
df=C.Counter(k for a in v.values() for k in a)
w={g:{k:(1+math.log(n))*math.log(37/df[k]) for k,n in a.items()} for g,a in v.items()}
def cos(a,b):
    s=sum(a[k]*b.get(k,0) for k in a); return s/(math.sqrt(sum(x*x for x in a.values())*sum(x*x for x in b.values())) or 1)
Z={(a,b):cos(w[a],w[b]) for a in w for b in w}
DI={'ことばと歴史':'humanities-general japanese foreign-languages history-geography cultural-studies philosophy-religion',
'社会のしくみ':'law politics-ir economics business policy-interdisciplinary-social welfare-community tourism',
'人と表現':'sociology-media psychology education arts sports-health home-economics',
'計算とものづくり':'information-computer data-science systems-management-eng electrical-electronic mechanical-aerospace architecture-civil',
'自然の法則':'mathematics physics-astronomy-earth chemistry applied-chemistry-materials',
'いのちと環境':'biology-life agriculture-food environment medicine pharmacy dentistry nursing-health'}
DI={k:x.split() for k,x in DI.items()}
def S(A,B): return sum(Z[a,b] for a in A for b in B)/len(A)/len(B)
