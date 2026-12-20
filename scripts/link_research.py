# 学科ごとに「研究の厚み」の付加情報を結びつける。
# 学科 → グループ → 科研費の中区分 → その大学の集計（大学内の重点分野、全国上位10）。
# 出力: data/research/department-research.json
import json,os
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p: json.load(open(os.path.join(REPO,p)))
rows=J("data/department-groups.json")
k2g=J("data/research/kaken-to-groups.json")["map"]
ku=J("data/research/kaken-by-university.json")["universities"]
univ_ids={u["name"]:u["id"] for u in J("data/universities.json")["universities"]}
g2mid={}
for mid,v in k2g.items():
  for g in v["groups"]: g2mid.setdefault(g,[]).append(mid)
out=[]
for r in rows:
  uid=univ_ids[r["univ"]]; u=ku.get(uid)
  mids=g2mid.get(r["group_id"],[])
  if not u: continue
  by={x["mid"]:x for x in u["by_mid"]}
  focus=[{"mid":m,"name":by[m]["name"],"share":by[m]["share"],"lq":by[m]["lq"],"count":by[m]["count"]} for m in mids if m in u["focus"]]
  top10=[b for b in u["national_top10"] if b["mid"] in mids]
  related=[{"mid":m,"name":by[m]["name"],"count":by[m]["count"],"share":by[m]["share"],"lq":by[m]["lq"]} for m in mids if m in by]
  out.append({"university":uid,"faculty":r["faculty"],"department":r["dept"],"group_id":r["group_id"],
    "university_focus":focus,"national_top10":top10,"related_fields":sorted(related,key=lambda x:-x["count"])})
json.dump({"_meta":{"description":"学科ごとの研究の厚み（付加情報）。値は学科ではなく『その大学の、その分野の研究者層』の指標。university_focus は大学内の重点分野、national_top10 は全国上位10入り（バッジ表示用）。","derived_from":["data/research/kaken-by-university.json","data/research/kaken-top10-r7.json","data/research/kaken-to-groups.json"]},"departments":out},open(os.path.join(REPO,"data/research/department-research.json"),"w"),ensure_ascii=False,indent=1)
print(len(out), sum(1 for o in out if o["university_focus"]), sum(1 for o in out if o["national_top10"]))
