# data/curriculum/{group}.json のタグから、グループ共通の土台と学科ごとの特色（珍しい概念）を数える。
# 使い方: python3 scripts/curriculum_features.py economics
import json,os,sys,collections
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g=sys.argv[1]
d=json.load(open(os.path.join(REPO,f"data/curriculum/{g}.json")))
C=d["concepts"]; deps=[x for x in d["departments"] if x["tags"]]
# 学科別の必修がなく weak_tags だけの学科も、弱い特色を出すために集計対象にする（土台の判定には入れない）。
deps_all=[x for x in d["departments"] if x["tags"] or x.get("weak_tags")]
n=len(deps); cnt=collections.Counter(t for x in deps for t in set(x["tags"]))
BASE=0.6; RARE=max(2,round(n*0.2))
MAX=10  # 特色として出す上限。選択必修・共通も含めて中身を見せる方針にあわせ、5件から広げた（2026-12-24）
base=[t for t,k in cnt.items() if k/n>=BASE]
# weak_tags: 学科別の必修がない学部で、学科専門科目群（選択必修の範囲）の分野を表す弱いタグ。
# 珍しさは tags と weak_tags を合わせた学科数で数え、features とは別に weak_features に出す。
cnt_all=collections.Counter(t for x in deps_all for t in set(x["tags"])|set(x.get("weak_tags",[])))
# core_tags: 選択必修・学科基幹の科目群から拾った概念（2026-12-21 拡充。土台の判定には入れず、特色の候補に加える）
# 必修タグのある学科の weak_tags（学科専門科目群の分野）も、学科基幹の科目群として core に含める（2026-12-21）
def core_of(x):
  return [t for t in dict.fromkeys(x.get("core_tags",[])+(x.get("weak_tags") or [] if x["tags"] else [])) if t not in x["tags"]]
cnt_core=collections.Counter(t for x in deps for t in set(x["tags"])|set(core_of(x)))
for x in deps_all:
  core=core_of(x)
  feats=sorted([t for t in x["tags"] if t not in base and cnt[t]<=RARE],key=lambda t:(cnt[t],t))
  feats+=sorted([t for t in core if t not in base and cnt_core[t]<=RARE],key=lambda t:(cnt_core[t],t))
  semi=sorted([t for t in x["tags"] if t not in base and cnt[t]>RARE],key=lambda t:(cnt[t],t))
  x["features"]=[{"concept":t,"label":C[t],"departments_with_it":cnt[t] if t in x["tags"] else cnt_core[t],"from":"required" if t in x["tags"] else "core"} for t in feats[:MAX]]
  wf=sorted([t for t in x.get("weak_tags",[]) if t not in x["tags"] and t not in base and cnt_all[t]<=RARE],key=lambda t:(cnt_all[t],t))
  x["weak_features"]=[{"concept":t,"label":C[t],"departments_with_it":cnt_all[t]} for t in wf[:MAX]]
  x["standard_type"]=not x["features"]  # 特色が無い学科は「標準型」と明示する（2026-12-20 ユーザー決定）
  semi+=sorted([t for t in core if t not in base and cnt_core[t]>RARE],key=lambda t:(cnt_core[t],t))
  x["shared_with_some"]=[{"concept":t,"label":C[t],"departments_with_it":cnt[t] if t in x["tags"] else cnt_core[t]} for t in semi]
d["_analysis"]={"departments_with_data":n,"base_threshold":BASE,"rare_threshold":RARE,"base":[{"concept":t,"label":C[t],"departments_with_it":cnt[t]} for t in sorted(base,key=lambda t:(-cnt[t],t))],"concept_counts":{t:cnt[t] for t in sorted(cnt,key=lambda t:(-cnt[t],t))}}
json.dump(d,open(os.path.join(REPO,f"data/curriculum/{g}.features.json"),"w"),ensure_ascii=False,indent=1)
print("n",n,"rare<=",RARE,"base",base); print(d["_analysis"]["concept_counts"])
for x in deps_all: print(x["university"],x["department"],[f["label"]+f"({f['departments_with_it']})" for f in x["features"]],"|",[f["label"]+f"({f['departments_with_it']})" for f in x["shared_with_some"]])
