# data/curriculum/{group}.json のタグから、グループ共通の土台と学科ごとの特色（珍しい概念）を数える。
# 使い方: python3 scripts/curriculum_features.py economics
import json,os,sys,collections
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g=sys.argv[1]
d=json.load(open(os.path.join(REPO,f"data/curriculum/{g}.json")))
C=d["concepts"]; deps=[x for x in d["departments"] if x["tags"]]
n=len(deps); cnt=collections.Counter(t for x in deps for t in set(x["tags"]))
BASE=0.6; RARE=max(2,round(n*0.2))
base=[t for t,k in cnt.items() if k/n>=BASE]
for x in deps:
  feats=sorted([t for t in x["tags"] if t not in base and cnt[t]<=RARE],key=lambda t:(cnt[t],t))
  semi=sorted([t for t in x["tags"] if t not in base and cnt[t]>RARE],key=lambda t:(cnt[t],t))
  x["features"]=[{"concept":t,"label":C[t],"departments_with_it":cnt[t]} for t in feats[:5]]
  x["shared_with_some"]=[{"concept":t,"label":C[t],"departments_with_it":cnt[t]} for t in semi]
d["_analysis"]={"departments_with_data":n,"base_threshold":BASE,"rare_threshold":RARE,"base":[{"concept":t,"label":C[t],"departments_with_it":cnt[t]} for t in sorted(base,key=lambda t:-cnt[t])],"concept_counts":{t:cnt[t] for t in sorted(cnt,key=lambda t:-cnt[t])}}
json.dump(d,open(os.path.join(REPO,f"data/curriculum/{g}.features.json"),"w"),ensure_ascii=False,indent=1)
print("n",n,"rare<=",RARE,"base",base); print(d["_analysis"]["concept_counts"])
for x in deps: print(x["university"],x["department"],[f["label"]+f"({f['departments_with_it']})" for f in x["features"]],"|",[f["label"]+f"({f['departments_with_it']})" for f in x["shared_with_some"]])
