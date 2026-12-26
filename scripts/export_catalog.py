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

# 用語解説（ポップアップ用、data/curriculum/concept-glossary.csv。未記入は null）
glossary = {}
_gp = os.path.join(ROOT, "data/curriculum/concept-glossary.csv")
if os.path.exists(_gp):
    for r in csv.DictReader(open(_gp, encoding="utf-8-sig")):
        glossary.setdefault(r["group_id"], {})[r["concept"]] = {"label": r["label"], "explanation": r.get("explanation") or None, "social": r.get("social") or None, "strengths": [x for x in (r.get("strengths") or "").split(";") if x]}

links = {}
_lp = os.path.join(ROOT, "data/links/department-links.json")
if os.path.exists(_lp):
    links = {(d["university"], d["faculty"], d["department"]): d for d in J("data/links/department-links.json")["departments"]}

# 学科の基礎データ（最初に集めた学部・学科一覧 data/universities.json と、新設・改組の履歴）
gmajor = {g["id"]: g.get("major") for g in groups}
reorg = J("data/research/reorganizations.json")["events"]
TYPE = {"private": "私立", "national": "国立", "public": "公立"}
def basic(uid, faculty, department, gid):
    u = unis.get(uid, {})
    fac = next((f for f in u.get("faculties", []) if f["name"] == faculty), None)
    ev = [e for e in reorg if e["university"] == uid and (faculty in e["target"] or department in e["target"])]
    return {
        "type": TYPE.get(u.get("type"), u.get("type")),
        "major": gmajor.get(gid),
        "faculty_departments": (fac or {}).get("departments"),
        "faculty_url": (fac or {}).get("url"),
        # 学科ではなくメジャー・コース・プログラムを並べている学部の、単位の種類（画面の UNIT）と一言
        "unit": (fac or {}).get("unit"),
        "unit_note": (fac or {}).get("unit_note"),
        "faculty_list_source": u.get("faculty_list_source"),
        "retrieved": u.get("retrieved"),
        "reorganizations": [{k: e.get(k) for k in ("year", "kind", "target", "source_url")} for e in ev],
    }

# 入試・学生・進路（Kei-Net、scripts/keinet_fetch.py → link_admissions.py）
_adm_path = os.path.join(ROOT, "data/admissions/by-department.json")
adm = J("data/admissions/by-department.json")["departments"] if os.path.exists(_adm_path) else {}

# 学部を跨いだ特色（scripts/curriculum_cross.py）
_cp = os.path.join(ROOT, "data/curriculum/cross-features.json")
cross = J("data/curriculum/cross-features.json")["departments"] if os.path.exists(_cp) else {}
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
            # 必修・選択必修・専門領域（weak_tags）のどれで登録していても、土台にあたる分野は「グループ共通の土台」に出す
            "group_base": [x["concept"] for x in base if x["concept"] in d.get("tags", []) + (d.get("core_tags") or []) + (d.get("weak_tags") or [])],
            "features": [x["concept"] for x in ft.get("features", [])],
            # 選択必修・学科基幹の科目群から拾った特色（features の中で必修でないもの）
            "features_from_core": [x["concept"] for x in ft.get("features", []) if x.get("from") == "core"],
            "cross_features": [{"field": c["field"], "departments_with_field": c["departments_with_field"],
                                "concepts": [x["concept"] for x in c["concepts"]]}
                               for c in cross.get(f'{d["university"]}|{d["faculty"]}|{d["department"]}', [])],
            # 必修タグのある学科では weak_tags も features に入るので、同じ概念を二重に出さない
            "weak_features": [x["concept"] for x in ft.get("weak_features", []) if x["concept"] not in {y["concept"] for y in ft.get("features", [])}],
            "standard_type": ft.get("standard_type", False) if d.get("tags") else None,
            # 弱いタグのうち土台・弱い特色に出ないものは「一部と共通」に出す（必修タグがある学科も同様。ICUのメジャーなど）
            "shared_with_some": [x["concept"] for x in ft.get("shared_with_some", [])] + [
                t for t in d.get("weak_tags", []) if t not in {x["concept"] for x in base}
                and t not in {x["concept"] for x in ft.get("weak_features", [])}
                and t not in {x["concept"] for x in ft.get("shared_with_some", [])}
                and t not in {x["concept"] for x in ft.get("features", [])}
                and t not in (d.get("tags") or [])],
            "required": d.get("required", []),
            "core_source": "／".join(filter(None, [d.get("core_source"), "学科専門科目群（選択必修・学科基幹）" if d.get("tags") and d.get("weak_tags") else None])) or None,
            "research_focus": [x["name"] for x in rs.get("university_focus", [])],
            "national_top10": [f'{x["name"]}（{x["rank"]}位）' for x in rs.get("national_top10", [])],
            "note": d.get("note"), "source_url": d.get("source_url"),
            "faculty_page": links.get(key, {}).get("faculty_page"),
            "researcher_search": [f'{r["keyword"]} {r["url"]}' for r in links.get(key, {}).get("researchers", [])],
            "basic": basic(d["university"], d["faculty"], d["department"], gid),
            "admissions": adm.get(f'{d["university"]}|{d["faculty"]}|{d["department"]}'),
        })

os.makedirs(os.path.join(ROOT, "data/export"), exist_ok=True)
meta = {"generated": datetime.date.today().isoformat(), "count": len(rows),
        "description": "学科ごとのカリキュラム特色と研究の厚みの一覧（scripts/export_catalog.py で生成）。"}
meta["note"] = "group_base/features/weak_features/shared_with_some は概念ID。表示名と用語解説は glossary[group_id][概念ID]（label, explanation, social=社会での役立ち, strengths=強みラベルID）を引く。"
strengths = {x["id"]: x["label"] for x in json.load(open(os.path.join(ROOT, "data/curriculum/strengths.json"), encoding="utf-8"))["labels"]}
# 学部共通の特色（scripts/curriculum_group_common.py）: その分野でどういう学問を学ぶのか
_gc = os.path.join(ROOT, "data/curriculum/group-common.json")
group_common = {g: [c["concept"] for c in v["common"]] for g, v in J("data/curriculum/group-common.json")["groups"].items()} if os.path.exists(_gc) else {}
json.dump({"_meta": meta, "departments": rows, "glossary": glossary, "strengths": strengths, "group_common": group_common}, open(os.path.join(ROOT, "data/export/catalog.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# CSV は資料集の形: 属性ごとの列に、概念の表示名（ラベル）を並べる
CONCEPT_COLS = {"group_base": "グループ共通の土台", "features": "特色", "weak_features": "特色（専門領域・授業例）", "shared_with_some": "一部と共通"}
HEAD = {"group_id": "グループID", "group_name": "グループ", "university": "大学ID", "university_name": "大学", "faculty": "学部",
        "department": "学科", "year": "資料年度", "status": "データ状況", "standard_type": "標準型", "required": "根拠（必修科目）",
        "research_focus": "大学内の重点研究分野", "national_top10": "全国上位10", "note": "注記", "source_url": "出典",
        "faculty_page": "学部ページ", "researcher_search": "研究者検索（KAKEN）", "admissions": "入試・学生・進路（Kei-Net）", "basic": "基礎データ", "features_from_core": "特色のうち科目群から", "cross_features": "学部を跨いだ特色", **CONCEPT_COLS}
STATUS = {"required": "必修から抽出", "weak_only": "専門領域・授業例のみ", "no_data": "未取得"}
with open(os.path.join(ROOT, "data/export/catalog.csv"), "w", encoding="utf-8-sig", newline="") as fp:
    cols = list(rows[0].keys())
    w = csv.writer(fp); w.writerow([HEAD.get(c, c) for c in cols])
    for r in rows:
        g = glossary.get(r["group_id"], {})
        out = []
        for c in cols:
            v = r[c]
            if c in CONCEPT_COLS: v = [g.get(x, {}).get("label", x) for x in v]
            if c == "status": v = STATUS.get(v, v)
            if c == "features_from_core": v = [g.get(x, {}).get("label", x) for x in v]
            if c == "cross_features": v = [f'{x["field"]}（' + "・".join(g.get(t, {}).get("label", t) for t in x["concepts"]) + "）" for x in v]
            if c == "standard_type": v = {True: "標準型", False: "", None: ""}[v]
            if c == "admissions":
                a = v or {}; b = a.get("border") or {}; st = a.get("students") or {}; pr = a.get("progress") or {}; se = a.get("selection") or {}
                v = " / ".join(x for x in [
                    f'偏差値 {b["value"]}（{b["label"]}）' if b else "",
                    f'学生数 {int(st["total"])}' + (f'（男{int(st["male"])}・女{int(st["female"])}）' if st.get("male") is not None else "") if st else "",
                    f'進学率 {pr["rate"]}%（{pr["label"]}）' if pr else "",
                    "総合型: " + "、".join(se.get("ao") or []) if se.get("ao") else "",
                    "公募推薦: " + "、".join(se.get("rec") or []) if se.get("rec") else ""] if x)
            out.append(" / ".join(v) if isinstance(v, list) else v)
        w.writerow(out)
print(len(rows), "rows ->", "data/export/catalog.json, data/export/catalog.csv")
