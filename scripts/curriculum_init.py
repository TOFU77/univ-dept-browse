# グループの調査用ファイル data/curriculum/{group}.json の雛形を作る（既存の記入は残す）。
# data/department-groups.json からそのグループの学科を拾い、未登録の学科だけ空の枠を追加する。
# 使い方: python3 scripts/curriculum_init.py <group_id>
import json,os,sys
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p: json.load(open(os.path.join(REPO,p)))
g=sys.argv[1]
groups={x["id"]:x for x in J("data/groups.json")["groups"]}
if g not in groups: sys.exit(f"unknown group: {g}")
uid={u["name"]:u["id"] for u in J("data/universities.json")["universities"]}
rows=[r for r in J("data/department-groups.json") if r["group_id"]==g]
path=os.path.join(REPO,f"data/curriculum/{g}.json")
if os.path.exists(path): d=json.load(open(path))
else:
  d={"_meta":{"group_id":g,"group_name":groups[g]["name"],"description":"学科ごとの『全員が通る科目』（必修・選択必修の中心・入口の仕組み）と、それを概念にそろえたタグ。","method":"notes/curriculum-concepts.md","retrieved":None},"concepts":{},"departments":[]}
have={(x["university"],x["faculty"],x["department"]) for x in d["departments"]}
added=0
for r in rows:
  dept=r["dept"].replace("（学科区分なし／未確認）","（学科区分なし）")
  k=(uid[r["univ"]],r["faculty"],dept)
  if k in have: continue
  d["departments"].append({"university":k[0],"faculty":k[1],"department":k[2],"year":None,"required":[],"tags":[],"reference":[],"note":None,"source_url":None})
  added+=1
os.makedirs(os.path.dirname(path),exist_ok=True)
json.dump(d,open(path,"w"),ensure_ascii=False,indent=1)
print(f"{path}: {len(d['departments'])} departments ({added} added)")
