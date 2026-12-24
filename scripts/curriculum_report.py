# data/curriculum/{group}.features.json から読みやすいまとめ notes/curriculum-{group}.md を作る。
import json,os,sys
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g=sys.argv[1]
d=json.load(open(os.path.join(REPO,f"data/curriculum/{g}.features.json")))
U={u["id"]:u["name"] for u in json.load(open(os.path.join(REPO,"data/universities.json")))["universities"]}
A=d["_analysis"]; n=A["departments_with_data"]
L=[f"# カリキュラムから見た学科の特色（{g}）","",
f"方法は `notes/curriculum-concepts.md`。このファイルは `scripts/curriculum_report.py` で生成。元データ: `data/curriculum/{g}.json`（科目と出典）、`data/curriculum/{g}.features.json`（集計結果）。","",
f"- 対象: データを取れた{n}学科。",
f"- **グループ共通の土台**（{int(A['base_threshold']*100)}%以上の学科で全員が通る）: "+("、".join(f"{b['label']}（{b['departments_with_it']}学科）" for b in A["base"]) or "なし（学科ごとに入口がばらばら）"),
f"- **特色**: 土台以外で、{A['rare_threshold']}学科以下にしかない概念。かっこ内はその概念を持つ学科数。",
"- **一部と共通**: 特色ほど珍しくはないが、全体の土台でもないもの。",
"- **特色（専門領域・授業例）**: 学科別の必修がない学部で、学科の専門科目群（その中から一定単位を選ぶ）の分野から出したもの。必修ほど確かな共通基盤ではない。",""]
for x in d["departments"]:
  L.append(f"## {U[x['university']]} {x['faculty']} {x['department']}"+(f"（{x['year']}年度資料）" if x.get('year') else ""))
  if not x["tags"] and not x.get("weak_tags"):
    L.append(f"- データ未取得: {x.get('note','')}"); L.append(""); continue
  f=x.get("features",[]); s=x.get("shared_with_some",[])
  if not x["tags"]: L.append("- 特色: 学科別の必修科目を確認できず（下の専門領域・授業例を参照）")
  else: L.append("- 特色: "+("、".join(f"{a['label']}（{a['departments_with_it']}）" for a in f) if f else "標準型（この分野の王道の構成。下の「一部と共通」と研究の厚みで違いを見る）"))
  w=x.get("weak_features",[])
  if w: L.append("- 特色（専門領域・授業例）: "+"、".join(f"{a['label']}（{a['departments_with_it']}）" for a in w))
  if s: L.append("- 一部と共通: "+"、".join(f"{a['label']}（{a['departments_with_it']}）" for a in s))
  L.append("- 根拠: "+" / ".join(x["required"]))
  if x.get("reference"): L.append("- 参考（希望者のみ等）: "+"、".join(x["reference"]))
  if x.get("note"): L.append("- 注記: "+x["note"])
  L.append(f"- 出典: {x['source_url']}"); L.append("")
open(os.path.join(REPO,f"notes/curriculum-{g}.md"),"w").write("\n".join(L))
