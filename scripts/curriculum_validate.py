# data/curriculum/{group}.json の記入をチェックする。問題があれば終了コード1。
# - tags が concepts に定義済みか / tags があるのに source_url が無くないか / 記入済みの学科数
# 使い方: python3 scripts/curriculum_validate.py <group_id>（ALLOW_BLANK=1 なら未記入の学科を認める。記入の途中用）
import json,os,sys
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g=sys.argv[1]
d=json.load(open(os.path.join(REPO,f"data/curriculum/{g}.json")))
C=d.get("concepts",{}); errs=[]; filled=0
for x in d["departments"]:
  name=f"{x['university']} {x['faculty']} {x['department']}"
  for t in x.get("tags",[])+x.get("weak_tags",[])+x.get("core_tags",[]):
    if t not in C: errs.append(f"{name}: 未定義のタグ {t}")
  if x.get("tags"):
    filled+=1
    if not x.get("source_url"): errs.append(f"{name}: source_url がない")
    if not x.get("required"): errs.append(f"{name}: required（根拠の科目）がない")
  elif not x.get("note") and not os.environ.get("ALLOW_BLANK"): errs.append(f"{name}: 未記入（未取得なら note に理由を書く）")
unused=[t for t in C if not any(t in x.get("tags",[])+x.get("weak_tags",[])+x.get("core_tags",[]) for x in d["departments"])]
print(f"{g}: {filled}/{len(d['departments'])} 学科記入済み")
if unused: print("使われていない概念:", ", ".join(unused))
for e in errs: print("NG", e)
sys.exit(1 if errs else 0)
