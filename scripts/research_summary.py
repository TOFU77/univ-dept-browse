# data/research の集計結果から notes/research-summary.md（大学別の読みやすいまとめ）を作る。
import json,os
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p: json.load(open(os.path.join(REPO,p)))
d=J('data/research/kaken-by-university.json')['universities']
U={u["id"]:u["name"] for u in J('data/universities.json')['universities']}
R=J('data/research/reorganizations.json')['events']
s=lambda n:n.replace('およびその関連分野','')
L=["# 研究の厚みと新設・改組（大学別まとめ）","",
"学科の特色の付加情報です。値は学科そのものではなく「その大学の、その分野の研究者層」を表します。このファイルは `scripts/research_summary.py` で生成しています。","",
f"- **大学内の重点分野**: KAKEN（科研費データベース）で、研究開始2021〜2025年度の新規採択（特別研究員奨励費を除く）を中区分別に数え、対象{len(U)}校全体と比べて相対的に多い分野（特化係数1.3以上、5件以上かつ大学全体の2%以上）。特化係数の大きい順にすべて。元データ: `data/research/kaken-by-university.json` の `focus` と `by_mid`。",
"- **全国上位10**: 日本学術振興会の公表表「中区分別採択件数上位10機関（過去5年累計、令和7年度）」に入っている分野。順位順にすべて。元データ: `data/research/kaken-top10-r7.json`（大学別に引いたものは `kaken-by-university.json` の `national_top10`）。アプリではバッジで表示。",
"- **新設・改組**: 2015年以降、大学公式の発表から。元データ: `data/research/reorganizations.json`。","",
"出典: [KAKEN](https://kaken.nii.ac.jp/)、[JSPS 科研費の配分について 令和7年度](https://www.jsps.go.jp/j-grantsinaid/27_kdata/kohyo/r07_01.html)。取得日は大学ごとに `kaken-by-university.json` の `retrieved`。",""]
for uid,v in d.items():
  by={x["mid"]:x for x in v["by_mid"]}
  L.append(f"## {U[uid]}（新規採択 {v['total_new_awards']}件）")
  f=[f"{s(by[m]['name'])}（{by[m]['count']}件、係数{by[m]['lq']}）" for m in v["focus"]]
  L.append("- 大学内の重点分野: "+("、".join(f) if f else "該当なし"))
  b=sorted(v["national_top10"],key=lambda x:(x["rank"],x["mid"]))
  L.append(f"- 全国上位10（{len(b)}分野）: "+("、".join(f"{s(x['name'])} {x['rank']}位" for x in b) if b else "なし"))
  ev=[e for e in R if e["university"]==uid]
  L.append("- 新設・改組: "+("、".join(f"{e['year'] or '年未確認'} {e['kind']} {e['target']}" for e in ev) if ev else "2015年以降の確認なし"))
  L.append("")
open(os.path.join(REPO,'notes/research-summary.md'),'w').write("\n".join(L))
