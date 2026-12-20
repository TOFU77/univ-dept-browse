"""全グループのカリキュラム集計と研究の厚みを、学科ごとの1つの表に書き出す。

出力:
  data/export/catalog.json  学科ごとのレコード（アプリやほかのスクリプトが読む用）
  data/export/catalog.csv   同じ内容の一覧表（表計算ソフトで見る用）
元データは data/curriculum/*.features.json と data/research/department-research.json。
"""
import csv, glob, json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))

unis = {u["id"]: u for u in J("data/universities.json")["universities"]} if isinstance(J("data/universities.json"), dict) else {u["id"]: u for u in J("data/universities.json")}
groups = J("data/groups.json")
groups = groups.get("groups", groups) if isinstance(groups, dict) else groups
gname = {g["id"]: g.get("name") for g in groups}
research = {(d["university"], d["faculty"], d["department"]): d for d in J("data/research/department-research.json")["departments"]}

# 高校生向けの言い換え（data/curriculum/concept-phrases.csv、空なら label を使う）
phr = {}
_pp = os.path.join(ROOT, "data/curriculum/concept-phrases.csv")
if os.path.exists(_pp):
    for r in csv.DictReader(open(_pp, encoding="utf-8-sig")):
        if r.get("phrase"):
            phr[(r["group_id"], r["concept"])] = r["phrase"]

def summarize(gid, base, ft, has_tags):
    """学科の一行概説。型に概念の言い換えを差し込むだけ（文章生成はしない）。"""
    P = lambda xs: "、".join(phr.get((gid, x["concept"]), x["label"]) for x in xs)
    parts = []
    if base:
        parts.append(f"どの大学でも学ぶ土台は{P(base)}。")
    if ft.get("features"):
        parts.append(f"ここならではは{P(ft['features'])}。")
    elif has_tags:
        parts.append("王道の構成（標準型）。")
    if ft.get("shared_with_some"):
        parts.append(f"一部の大学と共通して{P(ft['shared_with_some'])}。")
    if ft.get("weak_features"):
        parts.append(f"選んで学ぶ専門は{P(ft['weak_features'])}。")
    return "".join(parts) or None

links = {}
_lp = os.path.join(ROOT, "data/links/department-links.json")
if os.path.exists(_lp):
    links = {(d["university"], d["faculty"], d["department"]): d for d in J("data/links/department-links.json")["departments"]}

rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.features.json"))):
    gid = os.path.basename(f)[: -len(".features.json")]
    src = J(f"data/curriculum/{gid}.json")
    fj = J(f"data/curriculum/{gid}.features.json")
    base = fj.get("_analysis", {}).get("base", [])
    feats = {(d["university"], d["faculty"], d["department"]): d for d in J(f"data/curriculum/{gid}.features.json")["departments"]}
    for d in src["departments"]:
        key = (d["university"], d["faculty"], d["department"])
        ft = feats.get(key, {})
        rs = research.get(key, {})
        rows.append({
            "group_id": gid, "group_name": gname.get(gid),
            "university": d["university"], "university_name": unis.get(d["university"], {}).get("name"),
            "faculty": d["faculty"], "department": d["department"], "year": d.get("year"),
            "status": "required" if d.get("tags") else ("weak_only" if d.get("weak_tags") else "no_data"),
            "summary": summarize(gid, base, ft, bool(d.get("tags"))) if (d.get("tags") or d.get("weak_tags")) else None,
            "features": [x["label"] for x in ft.get("features", [])],
            "weak_features": [x["label"] for x in ft.get("weak_features", [])],
            "standard_type": ft.get("standard_type", False) if d.get("tags") else None,
            "shared_with_some": [x["label"] for x in ft.get("shared_with_some", [])],
            "required": d.get("required", []),
            "research_focus": [x["name"] for x in rs.get("university_focus", [])],
            "national_top10": [f'{x["name"]}（{x["rank"]}位）' for x in rs.get("national_top10", [])],
            "note": d.get("note"), "source_url": d.get("source_url"),
            "faculty_page": links.get(key, {}).get("faculty_page"),
            "researcher_search": [f'{r["keyword"]} {r["url"]}' for r in links.get(key, {}).get("researchers", [])],
        })

os.makedirs(os.path.join(ROOT, "data/export"), exist_ok=True)
meta = {"generated": datetime.date.today().isoformat(), "count": len(rows),
        "description": "学科ごとのカリキュラム特色と研究の厚みの一覧（scripts/export_catalog.py で生成）。"}
json.dump({"_meta": meta, "departments": rows}, open(os.path.join(ROOT, "data/export/catalog.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cols = list(rows[0].keys())
with open(os.path.join(ROOT, "data/export/catalog.csv"), "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=cols); w.writeheader()
    for r in rows:
        w.writerow({k: (" / ".join(v) if isinstance(v, list) else v) for k, v in r.items()})
print(len(rows), "rows ->", "data/export/catalog.json, data/export/catalog.csv")
