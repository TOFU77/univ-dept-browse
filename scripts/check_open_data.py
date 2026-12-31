"""配布用データ（docs/data/）の検査。元データと照合する。先に scripts/open_data.py で作っておく。"""
import csv
import json
import re
from collections import Counter

from open_data import ROOT, SITE, curriculum, load
from open_data_core import inspect

err, t = inspect(ROOT / "docs", SITE)
assert not err, err

# つながりの両端が、どれかの表にある
ids = {}
for name, key in (("departments", "department_id"), ("groups", "group_id"), ("concepts", "concept_id"), ("topics", "topic_id"),
                  ("qualifications", "qualification_id"), ("kaken_categories", "kaken_id"), ("vocabulary", "id")):
    got = [r[key] for r in t[name]]
    assert len(got) == len(set(got)), f"{name}: 番号が重複"
    ids |= dict.fromkeys(got, name)
words = Counter(v["code_type"] for v in t["vocabulary"])
rel = t["relations"]
assert len({(r["relation"], r["from_id"], r["to_id"]) for r in rel}) == len(rel), "同じつながりが重複"
for r in rel:
    assert r["from_id"] in ids and r["to_id"] in ids, r
    assert ids[r["relation"]] == ids[r["basis"]] == "vocabulary", r
for d in t["departments"] + t["concepts"]:
    assert d["group_id"] in ids, d
for q in t["qualifications"]:
    assert ids[q["route"]] == "vocabulary", q
for k in t["kaken_categories"]:
    assert set(k["parent_ids"]) <= ids.keys() and (k["parent_ids"] or k["level"] == "large"), k

# 件数を元データと照合する
n = Counter(r["relation"] for r in rel)
rows = [d for _, d in curriculum()]
catalog = load("data/export/catalog.json")
assert len(t["departments"]) == len(rows) == len(catalog["departments"]) == n["department_in_group"]
assert n["department_teaches_concept"] == sum(len({*d["tags"], *(d.get("core_tags") or []), *(d.get("weak_tags") or [])}) for d in rows)
required = Counter(r["from_id"] for r in rel if r["basis"] == "required")
for d in rows:
    assert required["department:" + "|".join((d["university"], d["faculty"], d["department"]))] == len(set(d["tags"])), d["department"]
with open(ROOT / "data/taxonomy/concept-kaken-overrides.csv", encoding="utf-8-sig") as f:
    assert n["concept_in_kaken"] == sum(len(set(filter(None, r["codes"].split(";")))) for r in csv.DictReader(f))
quals = load("data/taxonomy/qualifications.json")["items"]
assert n["qualification_in_kaken"] == sum(len(q["codes"]) for q in quals)
assert len(t["concepts"]) == sum(map(len, catalog["glossary"].values()))

# 第三者のデータと作業メモが混ざっていない
text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/data").iterdir())
for bad in ("keinet.ne.jp", "up-j.shigaku.go.jp", "kaken.nii.ac.jp", "/mnt/", "project-files"):
    assert bad not in text, bad
data = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/data").glob("*.json"))
for d in rows:
    memo = d.get("note") or ""
    assert len(memo) < 12 or memo not in data, memo

# 画面と案内から、スクリプトなしのリンクでたどれる
page = re.sub(r"<script.*?</script>", "", (ROOT / "docs/index.html").read_text(encoding="utf-8"), flags=re.S)
assert '<a href="data/">研究・分析用データ</a>' in page
assert '<a href="guide/">' in page
# 紹介ページから開く学科が、すべて一覧にある（学科名が変わったら guide_page.py を実行し直す）
guide = (ROOT / "docs/guide/index.html").read_text(encoding="utf-8")
apps = {d["app_url"].replace(SITE, "../") for d in t["departments"]}
links = set(re.findall(r'href="(\.\./\?dept=[^"]+)"', guide))
assert links and links <= apps, links - apps
# 分野ページは、その分野の学科をすべて載せ、行き先のないリンクがない
for g in t["groups"]:
    p = ROOT / "docs/fields" / g["group_id"].split(":")[1] / "index.html"
    s = p.read_text(encoding="utf-8")
    want = {d["app_url"].replace(SITE, "../../") for d in t["departments"] if d["group_id"] == g["group_id"]}
    assert set(re.findall(r'href="(\.\./\.\./\?dept=[^"]+)"', s)) == want, p
    for h in re.findall(r'href="(\.\.?/[^"?]*)"', s):
        assert (p.parent / h).exists(), (p, h)
print("open data", len(rel), "relations", dict(n), "vocabulary", dict(words))
