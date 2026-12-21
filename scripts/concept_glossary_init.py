"""概念の用語解説（data/curriculum/concept-glossary.csv）の枠を作る・足りない行を足す。

列: group_id, concept, label, explanation, social（社会での役立ち）, strengths（強みラベルID、;区切り。data/curriculum/strengths.json）
- label は画面に出す属性ラベル（専門用語のまま）。
- explanation は、ラベルをタップしたときのポップアップに出す、高校生向けの口語の解説（数行）。
  例: 商法・会社法 →「会社がどう作られ、だれが決め、もうけをどう分けるか。そのルールを学びます。」
- 既にある explanation は上書きしない。新しい概念が増えたら再実行すると行が足される。
"""
import csv, glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data/curriculum/concept-glossary.csv")

old = {}
if os.path.exists(PATH):
    for r in csv.DictReader(open(PATH, encoding="utf-8-sig")):
        old[(r["group_id"], r["concept"])] = r

rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.json"))):
    if f.endswith(".features.json"):
        continue
    gid = os.path.basename(f)[:-5]
    for c, label in json.load(open(f, encoding="utf-8")).get("concepts", {}).items():
        o = old.get((gid, c), {})
        rows.append({"group_id": gid, "concept": c, "label": label, **{k: o.get(k, "") for k in ("explanation", "social", "strengths")}})

with open(PATH, "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=["group_id", "concept", "label", "explanation", "social", "strengths"], lineterminator="\r\n")
    w.writeheader(); w.writerows(rows)
print(len(rows), "concepts,", sum(1 for r in rows if r["explanation"]), "with explanation ->", os.path.relpath(PATH, ROOT))
