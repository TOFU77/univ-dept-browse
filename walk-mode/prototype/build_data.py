# 試作が読む walk-data.json を作り、分野アイコンを並べる。先に layout/draw.py を実行しておく
import json, shutil, sys, pathlib
HERE=pathlib.Path(__file__).resolve().parent; REPO=HERE.parents[1]
L=json.load(open(HERE.parent/'layout'/'town-layout.json')); A=REPO/'docs'/'app-data'
cat=json.load(open(A/'export'/'catalog.json')); links=json.load(open(A/'taxonomy'/'concept-kaken.json'))['links']
uni=json.load(open(A/'universities.json')); uni=uni.get('universities',uni) if isinstance(uni,dict) else uni
uni=sorted(uni,key=lambda u:u['display_order']); ui={u['id']:i for i,u in enumerate(uni)}
sys.path.insert(0,str(HERE.parent/'layout')); from similarity import DI
gd={g:k for k,v in DI.items() for g in v}; gd['liberal-arts-interdisciplinary']='中央広場'
gs=[g for g in json.load(open(A/'groups.json'))['groups'] if g['id'] in gd]; gi={g['id']:i for i,g in enumerate(gs)}
dep={(d['university'],d['faculty'],d['department'],d['group_id']):d for d in cat['departments']}
con=[];ci={}
def cid(g,k):
    if (g,k) not in ci:
        v=cat['glossary'][g][k]; ci[g,k]=len(con); con.append([v['label'],v.get('explanation',''),[x['code'] for x in links.get(f'{g}/{k}',[])]])
    return ci[g,k]
shops=[]
for s in L['shops']:
    d=dep[s['university'],s['faculty'],s['department'],s['group']]; ks=[]
    for k in d['features']+[k for q in d['cross_features'] for k in q['concepts']]+d['weak_features']+d['shared_with_some']+d['group_base']:
        if k not in ks: ks.append(k)
    shops.append([s['x'],s['y'],s['facing'],ui[s['university']],s['faculty'],s['department'],gi[s['group']],[cid(s['group'],k) for k in ks]])
out=dict(universities=[[u['id'],u['name']] for u in uni],groups=[[g['id'],g['name'],gd[g['id']]] for g in gs],concepts=con,shops=shops,paths=L['paths'],signs=L['signs'],balloons=L['balloons'],tower=L['tower'],station=L['station'])
json.dump(out,open(HERE/'walk-data.json','w'),ensure_ascii=False,separators=(',',':'))
(HERE/'icons').mkdir(exist_ok=True)
for g in gs: shutil.copy(REPO/'docs'/g['icon'],HERE/'icons')
print(len(shops),'店',len(con),'概念',(HERE/'walk-data.json').stat().st_size//1024,'KB')
