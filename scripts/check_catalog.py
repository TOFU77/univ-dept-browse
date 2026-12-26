"""公開データから学科・概念・出典の参照整合性を検査する。リポジトリ直下で実行。"""
import json
import re
from pathlib import Path

from university_order import ordered
from university_status import ITEMS, find_gaps, known, new_gaps


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


for path in ("data/export/catalog.json", "data/universities.json", "data/taxonomy/concept-kaken.json", "data/taxonomy/qualifications.json"):
    assert Path(path).read_bytes() == Path("docs/app-data", path.removeprefix("data/")).read_bytes(), path

catalog = load("docs/app-data/export/catalog.json")
rows = catalog["departments"]
universities = load("data/universities.json")["universities"]
assert [u["display_order"] for u in ordered(universities)] == list(range(1, len(universities) + 1)), "run scripts/university_order.py"
ids = {u["name"]: u["id"] for u in universities}
groups = load("data/department-groups.json")
registered = {(u["id"], f["name"], d) for u in universities for f in u["faculties"]
              for d in (f["departments"] or [])}
mapped = {(ids[r["univ"]], r["faculty"], r["dept"].replace("学科区分なし／未確認", "学科区分なし")): r["group_id"] for r in groups}
links = load("data/taxonomy/concept-kaken.json")["links"]
codes = {v["code"] for v in load("data/taxonomy/kakenhi_full_tree.json")["nodes"].values() if v["level"] == 3}
quals = load("docs/app-data/taxonomy/qualifications.json")
assert len({q["name"] for q in quals["items"]}) == len(quals["items"]), "国家資格の名前が重複"
for q in quals["items"]:
    assert q["codes"] and set(q["codes"]) <= codes, q["name"]
    assert q["route"] in quals["routes"] and q["work"] and q["how"] and q["retrieved"], q["name"]
    assert q["source_url"].startswith("https://"), q["name"]
keys = {(d["university"], d["faculty"], d["department"]) for d in rows}
assert registered <= keys
assert keys == set(mapped), keys ^ set(mapped)
assert len(keys) == len(rows) == len(groups)
for d in rows:
    u, f, name = key = d["university"], d["faculty"], d["department"]
    g = d["group_id"]
    assert mapped[key] == g
    concepts = {t for k in ("features", "group_base", "weak_features", "shared_with_some") for t in d[k]}
    for t in concepts:
        item = catalog["glossary"][g][t]
        assert set(item["strengths"]) <= catalog["strengths"].keys(), (key, t)
        assert all(x["code"] in codes for x in links[g + "/" + t] if x.get("code")), (key, t)
    # 資料の年度や受け皿の違う課程を取り違えていないか（大学ごとの約束）
    a = d["admissions"]
    if u == "uec":
        assert ("夜間主" in name) == ("夜間主" in a["students"]["label"])
    if u == "tuat" and f == "農学部":
        assert ("以外" in a["students"]["label"]) == (name != "共同獣医学科")
    # コースやプログラム単位で募集する大学は、別のコースの偏差値・学生数を付けていないか
    border = (a.get("border") or {}).get("label", "")
    if u == "gakugei":
        assert ("以外" in a["students"]["label"]) == name.startswith("教育支援専攻"), key
        assert ("以外" in a["employment"]["label"]) == name.startswith("教育支援専攻"), key
        head = {"初等": "初等－", "中等": "中等－", "教育": "教育－", "特別": "特別支援教育", "養護": "養護教育"}[name[:2]]
        assert all(x.startswith(head) for x in border.removeprefix("教育学部 ").split("・") if "－" in x), (key, border)
        if "（" in name and "教科コース" not in name:
            assert re.sub(r"(コース|プログラム)$", "", name.split("（")[1][:-1]) in border, (key, border)
    if u == "chiba" and "コース）" in name:
        course = name.split("（")[1].removesuffix("コース）")
        assert {"中学校": "中学－", "小中専門教科": "小中－"}.get(course, course) in border, (key, border)
    if (u, f) == ("ynu", "理工学部") and "EP）" in name:
        assert border.endswith("－" + name.split("（")[1].removesuffix("EP）")), (key, border)
    if (u, f) in (("tsukuba", "医学群"), ("chiba", "薬学部")):
        want = {"医学類": "（医学類）", "薬学科": "（薬学科）", "薬科学科": "（薬科学科）"}.get(name, "（医学類以外）")
        assert want in a["students"]["label"], key

# 値の欠けは、理由つきで data/known-gaps.json に記録したものだけを認める
missing = new_gaps(find_gaps(), known())
if missing:
    for u, items in missing.items():
        for k, v in items.items():
            print(f"NG {u} {ITEMS[k]}: {len(v)}件 {v[:5]}")
    raise SystemExit("埋めるか、確認できない理由を data/known-gaps.json に記録する（scripts/university_status.py --accept）")
assert all(v["reason"] for g in known().values() for v in g.values()), "data/known-gaps.json に理由のない欠けがある"
print(len(ids), "universities,", len(keys), "units,", len(links), "concepts")

# 医学科。専門科目の中身（教育の方式ではない）が体系樹の小区分から
# 実際に学科へ逆引きできることを検査する。画面の state.holders と同じ4列。
medicine = [d for d in rows if d["group_id"] == "medicine"]
assert {"keio", "utokyo", "isct"} <= {d["university"] for d in medicine}
medicine_fields = {
    "anatomy": "48010", "physiology": "48020", "pathology": "49020",
    "immunology": "49070", "oncology": "50020", "neuroscience": "51010",
    "psychiatry": "52030", "cardiology": "53020", "endocrinology": "54040",
    "emergency-medicine": "55060", "orthopedics": "56020",
    "public-health": "58030", "forensic-medicine": "58040",
}
for t, code in medicine_fields.items():
    assert code in codes and any(l.get("code") == code for l in links[f"medicine/{t}"]), t
    holders = [d for d in medicine if t in {c for k in ("features", "group_base", "weak_features", "shared_with_some") for c in d[k]}]
    assert len(holders) >= 2, (t, holders)
    assert all(d["source_url"] and (d["required"] or d["weak_features"]) for d in holders), t
    item = catalog["glossary"]["medicine"][t]
    assert all(item[k] for k in ("label", "explanation", "social", "strengths")), t
print(len(medicine), "medicine departments,", len(medicine_fields), "linked small fields")
