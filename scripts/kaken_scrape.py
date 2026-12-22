# KAKEN（科研費DB）から、対象大学の新規採択課題（研究開始2021〜2025年度）を一覧取得する。
# 使い方: KAKEN_RAW=/tmp/kaken_raw python3 scripts/kaken_scrape.py [大学id ...]
import os,re,json,sys,time,urllib.parse,subprocess,html
UNIVS={"waseda":["早稲田大学"],"keio":["慶應義塾大学"],"sophia":["上智大学"],"tus":["東京理科大学"],"icu":["国際基督教大学"],"meiji":["明治大学"],"aoyama":["青山学院大学"],"rikkyo":["立教大学"],"chuo":["中央大学"],"hosei":["法政大学"],"gakushuin":["学習院大学"],"jwu":["日本女子大学"],"utokyo":["東京大学"],"hitotsubashi":["一橋大学"],"kaiyodai":["東京海洋大学"],"tuat":["東京農工大学"],"uec":["電気通信大学"],"tufs":["東京外国語大学"],"musabi":["武蔵野美術大学"],"ocha":["お茶の水女子大学"],"isct":["東京科学大学","東京工業大学","東京医科歯科大学"]}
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
  json.dump(recs,open(os.path.join(os.environ.get("KAKEN_RAW","/tmp/kaken_raw"),uid+".json"),"w"),ensure_ascii=False)
  print(uid,total,len(recs),flush=True)
