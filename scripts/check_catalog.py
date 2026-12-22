"""公開データから学科・概念・出典の参照整合性を検査する。リポジトリ直下で実行。"""
import json
from collections import Counter
from pathlib import Path

from university_order import ordered


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


for path in ("data/export/catalog.json", "data/universities.json", "data/taxonomy/concept-kaken.json"):
    assert Path(path).read_bytes() == Path("docs", path).read_bytes(), path

catalog = load("docs/data/export/catalog.json")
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
keys = {(d["university"], d["faculty"], d["department"]) for d in rows}
assert registered <= keys
assert keys == set(mapped), keys ^ set(mapped)
assert len(keys) == len(rows) == len(groups)
added = {"kaiyodai": 8, "tuat": 11, "uec": 16, "tufs": 3, "musabi": 13, "ocha": 14}
assert Counter(d["university"] for d in rows if d["university"] in added) == added
for d in rows:
    u, f, name = key = d["university"], d["faculty"], d["department"]
    g = d["group_id"]
    assert mapped[key] == g
    concepts = {t for k in ("features", "group_base", "weak_features", "shared_with_some") for t in d[k]}
    for t in concepts:
        item = catalog["glossary"][g][t]
        assert set(item["strengths"]) <= catalog["strengths"].keys(), (key, t)
        if u in added:
            assert all(item[k] for k in ("label", "explanation", "social", "strengths")), (key, t)
            assert all(x["code"] in codes for x in links[g + "/" + t]), (key, t)
    if u not in added:
        continue
    assert concepts - {"seminar-thesis", "studio-final"}, key
    assert d["source_url"] and d["faculty_page"] and name in d["basic"]["faculty_departments"], key
    a = d["admissions"]
    assert a["students"]["total"] > 0 and a["border"]["value"] > 0, key
    if f != "共創工学部":
        assert a["progress"] and a["employment"]["categories"], key
    if u == "uec":
        assert ("夜間主" in name) == ("夜間主" in a["students"]["label"])
    if "夜間主" not in name:
        assert a["subjects"]["methods"] or a["subjects"]["groups"], key
    if u == "tuat" and f == "農学部":
        assert ("以外" in a["students"]["label"]) == (name != "共同獣医学科")
print(len(ids), "universities,", len(keys), "units,", len(links), "concepts")
