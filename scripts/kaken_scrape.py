# KAKEN（科研費DB）から、対象大学の新規採択課題（研究開始2021〜2025年度）を一覧取得する。
# 使い方: python3 scripts/kaken_scrape.py [大学id ...]（保存先は KAKEN_RAW、既定 /tmp/kaken_raw）
import os,re,json,sys,time,urllib.parse,subprocess,html
# 検索する機関名は data/universities.json の kaken_names（統合前の旧名も含む）
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIVS={u["id"]:u["kaken_names"] for u in json.load(open(f"{REPO}/data/universities.json"))["universities"]}
RAW=os.environ.get("KAKEN_RAW","/tmp/kaken_raw"); os.makedirs(RAW,exist_ok=True)
def get(url):
  for i in range(3):
    r=subprocess.run(["curl","-sS","--max-time","120",url],capture_output=True,text=True)
    if r.returncode==0 and r.stdout: return r.stdout
    time.sleep(5)
  raise SystemExit("fetch failed "+url)
def clean(t): return re.sub(r'(\s*\|\s*)+',' | ',html.unescape(re.sub(r'\s+',' ',re.sub('<[^>]+>',' | ',t))))
out={}
only=sys.argv[1:] or list(UNIVS)
for uid in only:
  recs=[]
  for name in UNIVS[uid]:
    st=1
    while True:
      q=urllib.parse.urlencode({"qe":name,"s1":2021,"s2":2025,"o1":1,"rw":500,"st":st})
      s=get("https://kaken.nii.ac.jp/ja/search/?"+q)
      total=int((re.search(r'([0-9][0-9,]*)件',s) or [0,'0'])[1].replace(',',''))
      items=re.split(r'<li class="listitem',s)[1:] or [x for x in re.split(r'listitem xfolkentry">',s)[1:]]
      for it in items:
        t=clean(it)
        def f(label):
          m=re.search(r'\| '+label+r' \| ([^|]+)',t); return m.group(1).strip() if m else None
        recs.append({"no":f("体系的番号"),"type":f("研究種目"),"section":f("審査区分"),"inst":f("研究機関"),"pi_aff":(re.search(r'研究代表者 \| [^|]+ \| ([^|]+)',t) or [None,None])[1]})
      st+=500
      time.sleep(1.5)
      if st>total: break
  out[uid]=recs
  json.dump(recs,open(os.path.join(RAW,uid+".json"),"w"),ensure_ascii=False)
  print(uid,total,len(recs),flush=True)
