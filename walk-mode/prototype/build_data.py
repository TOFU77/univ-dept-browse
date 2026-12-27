# 試作が読む walk-data.json を作り、分野アイコンを並べる。先に layout/draw.py を実行しておく
import csv, json, shutil, sys, pathlib
HERE=pathlib.Path(__file__).resolve().parent; REPO=HERE.parents[1]
L=json.load(open(HERE.parent/'layout'/'town-layout.json')); A=REPO/'docs'/'app-data'
cat=json.load(open(A/'export'/'catalog.json')); links=json.load(open(A/'taxonomy'/'concept-kaken.json'))['links']
uni=json.load(open(A/'universities.json')); uni=uni.get('universities',uni) if isinstance(uni,dict) else uni
uni=sorted(uni,key=lambda u:u['display_order']); ui={u['id']:i for i,u in enumerate(uni)}
sys.path.insert(0,str(HERE.parent/'layout')); from similarity import DI
gd={g:k for k,v in DI.items() for g in v}; gd['liberal-arts-interdisciplinary']='中央広場'
gs=[g for g in json.load(open(A/'groups.json'))['groups'] if g['id'] in gd]; gi={g['id']:i for i,g in enumerate(gs)}
dep={(d['university'],d['faculty'],d['department'],d['group_id']):d for d in cat['departments']}
sk=list(cat['strengths']); con=[];ci={}
def cid(g,k):
    if (g,k) not in ci:
        v=cat['glossary'][g][k]; ci[g,k]=len(con); con.append([v['label'],v.get('explanation',''),[x['code'] for x in links.get(f'{g}/{k}',[])],v.get('social',''),[sk.index(t) for t in v.get('strengths',[]) if t in sk]])
    return ci[g,k]
# 大分類ごとの建物: [facade の番号, 升目]
SLOT={'人文科学':[1,0],'芸術':[1,1],'社会科学':[1,2],'理学':[1,3],'工学':[2,0],'農学':[2,1],'保健':[2,2],'家政':[2,3],'教育':[3,0],'その他':[3,1]}
kicon={r['code']:[int(r['sheet'][14:16]),int(r['x']),int(r['y'])] for r in csv.DictReader(open(REPO/'assets'/'kaken-icons'/'kakenhi_icons_index.csv',encoding='utf-8-sig'))}
shops=[];detail=[]
for s in L['shops']:
    d=dep[s['university'],s['faculty'],s['department'],s['group']]; main=list(dict.fromkeys(d['features']+[k for q in d['cross_features'] for k in q['concepts']]+d['weak_features'])); common=[k for k in dict.fromkeys(d['shared_with_some']+d['group_base']) if k not in main]
    b=d.get('basic') or {}; a=d.get('admissions') or {}
    e=a.get('employment') or {}; sj=a.get('subjects') or {}
    if a.get('employment'): e={k:e.get(k) for k in('categories','original','label','year','total','top5_only','source_url')}
    ms=[dict(label=q.get('label'),methods=[dict(name=m['name'],capacity=m.get('capacity'),tabs=[dict(kind=t['kind'],total=t.get('total'),summary=t['summary'],note=t.get('note')) for t in m['tabs']]) for m in q.get('methods') or []]) for q in (sj.get('groups') or [dict(methods=sj.get('methods') or [])])]
    detail.append(dict(type=b.get('type'),unit=b.get('unit'),unit_note=b.get('unit_note'),reorg=[[r.get('year'),r.get('kind'),r.get('target')] for r in b.get('reorganizations') or []],
        border=a.get('border'),students=a.get('students'),progress=a.get('progress'),selection=a.get('selection'),subjects=dict(label=sj.get('label'),level=sj.get('level'),source_url=sj.get('source_url'),groups=ms) if sj else None,employment=e or None,
        top10=d.get('national_top10') or [],focus=d.get('research_focus') or [],required=d.get('required') or [],year=d.get('year'),page=d.get('faculty_page'),source=d.get('source_url')))
    shops.append([s['x'],s['y'],s['facing'],ui[s['university']],s['faculty'],s['department'],gi[s['group']],[cid(s['group'],k) for k in main],[cid(s['group'],k) for k in common]])
used={c for k in con for c in k[2]}; SC=json.load(open(REPO/'walk-mode'/'school-colors.json',encoding='utf-8'))['universities']
ev=json.load(open(REPO/'data'/'research'/'reorganizations.json'))['events']; tree=json.load(open(A/'taxonomy'/'kakenhi_full_tree.json'))['nodes']; qs=json.load(open(A/'taxonomy'/'qualifications.json'))['items']
# 置物に触れると出る話（hints.js）の材料
talk=dict(quals=[[q['name'],q['work'],q['how'],q['codes']] for q in qs],events=[[ui[e['university']],e['year'],e['kind'],e['target']] for e in ev if e['university'] in ui],fields={c:tree['S_'+c]['name'].removesuffix('関連') for c in sorted(used) if 'S_'+c in tree})
# 建物の絵を2組で使い分ける。1=国公立と女子大、0=そのほかの私立
WOMEN={'jwu','ocha'}; assert WOMEN<=set(ui)
out=dict(**talk,strengths=[[k,cat['strengths'][k]] for k in sk],kicon={c:kicon[c] for c in sorted(used) if c in kicon},streets=L['streets'],universities=[[u['id'],u['name'],*(SC[u['id']][k] for k in('main','sub')),int(u['type']!='private' or u['id'] in WOMEN)] for u in uni],groups=[[g['id'],g['name'],gd[g['id']],SLOT[g['major']]] for g in gs],concepts=con,shops=shops,paths=L['paths'],signs=L['signs'],balloons=L['balloons'],tower=L['tower'],station=L['station'])
# 気球でたどる系統樹。学べる学科のある枝だけを残す。大区分の呼び名と絵はカタログの体系樹に合わせる
LARGE=dict(A=('人文・社会','01010'),B=('理学','16010'),C=('機械・電気・建築','18010'),D=('材料・応用物理','26010'),E=('化学','32010'),F=('農学','38010'),G=('生物学','43010'),H=('薬学・基礎医学','47010'),I=('臨床医学・看護','52010'),J=('情報学','60010'),K=('環境学','63010'))
M={}
for n in tree.values():
    if n['level']==2:
        fs=[c[2:] for c in n['children_ids'] if c[2:] in talk['fields'] and c[2:] in kicon and any(c[2:] in con[k][2] for s in shops for k in s[7]+s[8])]
        if fs: M[n['code']]=[n['name'].removesuffix('およびその関連分野'),fs]
out['tree']=dict(L=[[*LARGE[n['code']],[m[2:] for m in n['children_ids'] if m[2:] in M]] for n in tree.values() if n['level']==1],M=M)
json.dump(out,open(HERE/'walk-data.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(detail,open(HERE/'walk-detail.json','w'),ensure_ascii=False,separators=(',',':'))
(HERE/'icons').mkdir(exist_ok=True)
for g in gs: shutil.copy(REPO/'docs'/g['icon'],HERE/'icons')
for d,src,pat in(('kaken','docs/assets/kaken-icons','kakenhi_icons_0*.png'),('strengths','docs/assets/strengths','*.png'),('art','walk-mode/assets/ready','*.[wj]*')):
    (HERE/d).mkdir(exist_ok=True)
    for f in (REPO/src).glob(pat): shutil.copy(f,HERE/d)
print(len(shops),'店',len(con),'概念',(HERE/'walk-data.json').stat().st_size//1024,'KB')
# 犬の絵と動きは共用の束から
for f,t in(('dog.webp','art/dog.webp'),('motion.js','dog.js')): shutil.copy(REPO/'assets'/'mascot'/'dog'/f,HERE/t)
# 地下街の並び。概念の番号が walk-data.json と同じなので、そのあとに作る
import subprocess
subprocess.run([sys.executable,str(HERE.parent/'layout'/'bundles.py')],check=True); shutil.copy(HERE.parent/'layout'/'under-layout.json',HERE/'under.json')
