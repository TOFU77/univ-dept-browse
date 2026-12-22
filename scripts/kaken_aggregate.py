# kaken_scrape.py の出力を中区分別に集計し data/research/kaken-by-university.json を作る。
import json,re,collections,sys
import os
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW=os.environ.get("KAKEN_RAW","/tmp/kaken_raw")
U={"waseda":["早稲田大学"],"keio":["慶應義塾大学"],"sophia":["上智大学"],"tus":["東京理科大学"],"icu":["国際基督教大学"],"meiji":["明治大学"],"aoyama":["青山学院大学"],"rikkyo":["立教大学"],"chuo":["中央大学"],"hosei":["法政大学"],"gakushuin":["学習院大学"],"jwu":["日本女子大学"],"utokyo":["東京大学"],"hitotsubashi":["一橋大学"],"kaiyodai":["東京海洋大学"],"tuat":["東京農工大学"],"uec":["電気通信大学"],"tufs":["東京外国語大学"],"musabi":["武蔵野美術大学"],"ocha":["お茶の水女子大学"],"isct":["東京科学大学","東京工業大学","東京医科歯科大学"]}
top=json.load(open(f"{REPO}/data/research/kaken-top10-r7.json"))
names={c["id"]:c["name"] for c in top["categories"]}
names.setdefault("80","複合領域（地域研究・観光学・ジェンダー等の小区分80xxx）")
EXCL={"特別研究員奨励費"}
def mid(sec):
  if not sec: return None
  m=re.match(r'(?:小区分|中区分)(\d{2})',sec)
  return m.group(1) if m else None
counts={}; fac={}
# 部分更新時は未取得校の件数・上位所属の並びを保持し、全校で特化係数を再計算する。
previous={}
if os.environ.get("KAKEN_INCREMENTAL")=="1":
  previous=json.load(open(f"{REPO}/data/research/kaken-by-university.json"))["universities"]
for uid,nm in U.items():
  try: recs=json.load(open(f"{RAW}/{uid}.json"))
  except FileNotFoundError:
    if uid not in previous: raise
    rows=previous[uid]["by_mid"]
    counts[uid]=collections.Counter({r["mid"]:r["count"] for r in rows})
    fac[uid]={r["mid"]:collections.Counter(r["top_faculties"]) for r in rows}
    continue
  if not recs: raise ValueError(f"Empty KAKEN data: {uid}")
  c=collections.Counter(); fc=collections.defaultdict(collections.Counter)
  for r in recs:
    if r["inst"] not in nm or r["type"] in EXCL: continue
    m=mid(r["section"])
    if not m: continue
    c[m]+=1
    aff=(r["pi_aff"] or "").replace("\xa0","").split(",")
    if len(aff)>1: fc[m][aff[1].strip()]+=1
  counts[uid]=c; fac[uid]=fc
pool=collections.Counter()
for c in counts.values(): pool.update(c)
P=sum(pool.values())
res={}
for uid,c in counts.items():
  n=sum(c.values()); rows=[]
  for m,k in c.items():
    lq=(k/n)/(pool[m]/P)
    rows.append({"mid":m,"name":names.get(m),"count":k,"share":round(k/n*100,1),"lq":round(lq,2),"top_faculties":[f for f,_ in fac[uid][m].most_common(3)]})
  rows.sort(key=lambda x:-x["count"])
  focus=[r for r in rows if r["count"]>=max(5,0.02*n) and r["lq"]>=1.3]
  focus.sort(key=lambda x:-x["lq"])
  badges=[]
  for cat in top["categories"]:
    for t in cat["top"]:
      if t["institution"] in U[uid]: badges.append({"mid":cat["id"],"name":cat["name"],"rank":t["rank"]})
  res[uid]={"total_new_awards":n,"by_mid":rows,"focus":[r["mid"] for r in focus],"national_top10":badges}
out={"_meta":{"description":"対象校の科研費 新規採択（研究開始2021〜2025年度、特別研究員奨励費を除く、研究代表者の所属機関で集計）を中区分別に数えたもの。share は大学内の比率（%）、lq は対象校全体に対する特化係数（1より大きいほどその大学で相対的に多い）。focus は件数が5件かつ大学全体の2%以上で lq≥1.3 の中区分を lq 順にすべて。national_top10 は JSPS 公表の中区分別上位10機関（過去5年累計）に入っている区分。","source":"KAKEN 科学研究費助成事業データベース（国立情報学研究所） https://kaken.nii.ac.jp/","retrieved":"2026-12-23","previous_retrieved":"既存15校は2026-12-20取得","method_note":"小区分は上2桁で中区分に集約。大区分のみ・研究活動スタート支援の旧区分など中区分に落とせないものは除外。"},"universities":res}
json.dump(out,open(f"{REPO}/data/research/kaken-by-university.json","w"),ensure_ascii=False,indent=1)
for uid,r in res.items():
  print(uid,r["total_new_awards"],[ (x, names.get(x,'')[:10]) for x in r["focus"]], [(b["mid"],b["rank"]) for b in r["national_top10"]][:6])
