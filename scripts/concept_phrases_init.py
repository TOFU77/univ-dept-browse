"""概念の言い換え辞書（data/curriculum/concept-phrases.csv）の枠を作る・足りない行を足す。

列: group_id, concept, label, phrase
- phrase は高校生向けの一行の言い換え（例: 商法・会社法 → 会社のしくみとルールを学ぶ）。空なら label を使う。
- 既にある phrase は上書きしない。新しい概念が増えたら再実行すると行が足される。
"""
import csv, glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data/curriculum/concept-phrases.csv")

old = {}
if os.path.exists(PATH):
    for r in csv.DictReader(open(PATH, encoding="utf-8-sig")):
        old[(r["group_id"], r["concept"])] = r.get("phrase", "")

rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.json"))):
    if f.endswith(".features.json"):
        continue
    gid = os.path.basename(f)[:-5]
    for c, label in json.load(open(f, encoding="utf-8")).get("concepts", {}).items():
        rows.append({"group_id": gid, "concept": c, "label": label, "phrase": old.get((gid, c), "")})

with open(PATH, "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=["group_id", "concept", "label", "phrase"])
    w.writeheader(); w.writerows(rows)
print(len(rows), "concepts,", sum(1 for r in rows if r["phrase"]), "with phrase ->", os.path.relpath(PATH, ROOT))
