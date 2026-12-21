# 選択必修・学科基幹の科目群を探すための抜き出し（2026-12-21）。使い方: python3 scripts/curriculum_core_extract.py <group> → /tmp/core/<group>.txt
# 資料（source_url）から「選択必修・基幹・コア」を含む行と、凡例で○=選択必修の表なら○の行を拾う。読んだ結果は data/curriculum/<group>.json の core_tags / core_source に人手で記入する。
# usage: python3 extract.py GROUP  -> /tmp/core/GROUP.txt  (keyword-context lines per department)
import json,sys,os,hashlib,subprocess,re,html
G=sys.argv[1]; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs('/tmp/core/cache',exist_ok=True)
d=json.load(open(f'{R}/data/curriculum/{G}.json'))
KW=re.compile(r'選択必修|必修選択|選択必須|必須選択|基幹科目|コア科目|学科基礎|専門基礎|専攻必修|Core|core')
BOIL=re.compile(r'単位を超|卒業に必要|充当|算入|超過|取得が必要|ガイダンス|登録番号|履修可能|不可')
out=[]
def get(url):
    h=hashlib.md5(url.encode()).hexdigest()[:12]; p=f'/tmp/core/cache/{h}'
    if not os.path.exists(p+'.txt'):
        subprocess.run(['curl','-sL','--max-time','60','-A','Mozilla/5.0','-o',p,url])
        b=open(p,'rb').read(5) if os.path.exists(p) else b''
        if b.startswith(b'%PDF'):
            subprocess.run(['pdftotext','-layout',p,p+'.txt'],stderr=subprocess.DEVNULL)
        else:
            t=open(p,'rb').read().decode('utf-8','ignore') if os.path.exists(p) else ''
            t=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S)
            t=html.unescape(re.sub(r'<[^>]+>','\n',t))
            open(p+'.txt','w').write(t)
    t=open(p+'.txt',errors='ignore').read() if os.path.exists(p+'.txt') else ''
    return re.sub(r'[ \t]{3,}','  ',t)
seenurl={}
LEG=re.compile(r'[○〇](印を付した科目は|を付した科目は|は|印は)?\s*[：:=＝]?\s*選択必修')
for x in d['departments']:
    u=x.get('source_url') or ''
    hdr=f"### {x['university']}|{x['department']} t={','.join(x.get('tags') or x.get('weak_tags') or [])}"
    if not u or 'waseda' in u:
        out.append(hdr+'\n(skip)'); continue
    if u in seenurl:
        out.append(hdr+f'\n(same source as {seenurl[u]})'); continue
    seenurl[u]=x['department']
    t=get(u); L=[l.strip() for l in t.splitlines() if l.strip()]
    if LEG.search(t):
        rows=[re.sub(r'\s+',' ',l)[:60] for l in L if re.search(r'(^|\s)[○〇](\s|$)',l) and re.search(r'[ぁ-んァ-ヶ一-龥]{3}',l)]
        out.append(hdr+' [○=選択必修]\n'+'\n'.join(rows[:40])); continue
    hits=[i for i,l in enumerate(L) if KW.search(l)]
    seen=set(); s=[]
    for i in hits:
        for j in range(i,min(i+3,len(L))):
            l=L[j]
            if j in seen or BOIL.search(l) or len(re.sub(r'[\d\s・、。（）()単位以上]','',l))<4: continue
            seen.add(j); k=re.sub(r'\s+',' ',l)[:110]
            if k not in s: s.append(k)
        if len(s)>=10: break
    out.append(hdr+(f' (len={len(L)})' if len(L)<60 else '')+'\n'+'\n'.join(s))
open(f'/tmp/core/{G}.txt','w').write('VOCAB '+'; '.join(f'{k}={v[:14]}' for k,v in d['concepts'].items())+'\n\n'+'\n'.join(out))
print(G, len(d['departments']))
