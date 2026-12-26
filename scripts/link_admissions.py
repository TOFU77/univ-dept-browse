"""Kei-Net から集めた入試・学生・進路データ（data/admissions/keinet.json）を学科に結びつける。

出力: data/admissions/by-department.json
  {"<university>|<faculty>|<department>": {
     "border":    {"value", "min", "max", "level", "label", "source_url"},
     "students":  {"total", "male", "female", "level", "label", "year", "source_url"},
     "progress":  {"graduates", "further_study", "employed", "rate", "level", "label", "year", "source_url"},
     "selection": {"ao": [方式], "rec": [方式], "level", "source_url"}}}
level は値がどの単位のものか（department / faculty / 科類 / 旧学部）。学科単位の値がなければ学部の値を使い、その旨を label に書く。
"""
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = json.load(open(os.path.join(ROOT, "data/admissions/keinet.json"), encoding="utf-8"))
_EMP = os.path.join(ROOT, "data/employment/by-faculty.json")
EMP = json.load(open(_EMP, encoding="utf-8"))["universities"] if os.path.exists(_EMP) else {}
CAT = json.load(open(os.path.join(ROOT, "data/export/catalog.json"), encoding="utf-8"))["departments"]

# 東大は一般選抜を科類で募集する。学部ごとの主な進学元の科類（進学選択の指定科類）を使う。
UTOKYO_KARUI = {
    "法学部": "文科一類", "経済学部": "文科二類", "文学部": "文科三類", "教育学部": "文科三類",
    "教養学部": None, "理学部": "理科一類", "工学部": "理科一類", "農学部": "理科二類",
    "薬学部": "理科二類", "医学部": "理科二類",
}
# 学部を改組した大学で、学生数・進路が旧学部でしか出ていないもの
OLD_FACULTY = {("chuo", "基幹理工"): "理工", ("chuo", "社会理工"): "理工", ("chuo", "先進理工"): "理工"}



def _load_official_students():
    import csv
    out = {}
    with open("data/admissions/students-official.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["university"], r["faculty"])] = {
                "total": int(r["total"]), "male": int(r["male"]), "female": int(r["female"]),
                "year": int(r["year"]), "source_url": r["source_url"]}
    return out


OFFICIAL_STUDENTS = _load_official_students()
# 一般選抜の方式と科目（scripts/keinet_subjects.py）
_SP = os.path.join(ROOT, "data/admissions/keinet-subjects.json")
SUBJ = json.load(open(_SP, encoding="utf-8")) if os.path.exists(_SP) else {"universities": {}}


def _slim(methods):
    """catalog 用に軽くする（教科ごとの要約・満点・ボーダー・備考だけ残す）"""
    out = []
    for m in methods:
        tabs = []
        for t in m["tabs"]:
            h = t.get("head", {})
            bd = next((v for k, v in h.items() if "ボーダー" in k and v), None)
            tabs.append({"kind": t["kind"], "total": t["total"], "border": bd,
                         "count": h.get("教科・科目数") or None, "summary": t["summary"], "weight": t.get("weight") or None, "note": t["note"] or None})
        out.append({"name": m["name"], "capacity": m["capacity"], "tabs": tabs})
    return out


def units_for(u, dep, names):
    """学科の中をコースやプログラムに分けて募集する大学で、タイルに対応する Kei-Net の募集単位を選ぶ。

    names は Kei-Net の募集単位名。対応を決めていない大学・学科なら None（ふつうの学科名の一致に任せる）。
    対応は決まっているが names に無いときは空のリストを返す（別のコースの値で埋めない）。
    """
    m = re.fullmatch(r"(.+?)（(.+)）", dep)
    course = re.sub(r"(コース|プログラム|EP)$", "", m.group(2)) if m else None
    want = None
    if u == "chiba" and dep == "薬学科":
        want = ["薬", "薬学科"]
    elif u == "chiba" and m:
        if course in ("中学校", "小中専門教科"):
            head = {"中学校": "中学－", "小中専門教科": "小中－"}[course]
            return [n for n in names if n.startswith(head)]
        want = [course]
    elif u == "gakugei":
        if course == "教科":  # 教科別のコースをまとめた1件
            return [n for n in names if n.startswith("初等－") and n.split("－")[1] in GAKUGEI_SUBJECTS]
        head = {"初等教育専攻": "初等－", "中等教育専攻": "中等－", "教育支援専攻": "教育－"}.get(m.group(1)) if m else ""
        want = [head + (course or re.sub(r"専攻$", "", dep)), dep]
    elif u == "ynu" and m:
        if course == "芸術・身体・発達支援系教育":
            return [n for n in names if n.startswith("芸術－")]
        want = [{"機械": "機械－", "数物": "数物－"}.get(dep[:2], "") + course]
    return None if want is None else [n for n in names if n in want]


GAKUGEI_SUBJECTS = {"国語", "社会", "数学", "理科", "音楽", "美術", "保健体育", "家庭", "英語", "ものづくり技術"}


def subjects_for(u, fac, dep):
    su = SUBJ["universities"].get(u)
    if not su:
        return None
    rows = su["departments"]
    if u == "utokyo":
        k = "理科三類" if (fac == "医学部" and "医学科" in dep) else UTOKYO_KARUI.get(fac)
        ks = [k] if k else ["文科一類", "文科二類", "文科三類", "理科一類", "理科二類"]
        pick = [r for r in rows if r["faculty"] in ks]
        if not pick:
            return None
        return {"level": "科類", "label": "・".join(r["faculty"] for r in pick) + "（入学時の科類）",
                "methods": _slim(pick[0]["methods"]) if len(pick) == 1 else None,
                "groups": [{"label": r["faculty"], "methods": _slim(r["methods"])} for r in pick] if len(pick) > 1 else None,
                "source_url": su["url"]}
    fr = [r for r in rows if nfac(r["faculty"]) == nfac(fac)]
    if not fr:
        return None
    named = {r["department"]: r for r in fr if r["department"]}
    units = units_for(u, dep, list(named))
    if units is not None and len(units) != 1:
        if u == "chiba" and dep == "薬学科":  # 薬学科の行は学科名が空で載っている
            units = None
        else:
            return {"level": "department", "label": dep + "（募集単位別）", "methods": None,
                    "groups": [{"label": n, "methods": _slim(named[n]["methods"])} for n in units],
                    "source_url": su["url"]} if units else None
    k = units[0] if units else dep_match(list(named), dep.replace("食糧", "食料"))
    if u == "chiba" and dep == "薬学科" and not units:
        k = None
    pre = [x for x in named if "－" in x and ndep(dep).startswith(ndep(x.split("－")[0])) and len(ndep(x.split("－")[0])) >= 1]
    if u == "ocha" and dep in ("芸術・表現行動学科", "人間社会科学科"):
        units = [r for r in fr if r["department"].startswith(dep[:2])]
        if units:
            return {"level": "department", "label": dep + "（募集単位別）", "methods": None,
                    "groups": [{"label": r["department"], "methods": _slim(r["methods"])} for r in units],
                    "source_url": su["url"]}
    if k:
        pick, lv = [named[k]], "department"
    elif pre:
        pick, lv = [named[x] for x in pre], "department"
    elif len(fr) == 1:
        pick, lv = fr, "faculty"
    elif "" in named or any(not r["department"] for r in fr):
        pick, lv = [r for r in fr if not r["department"]], "faculty"  # 学部共通の方式（中央 文学部など）
    elif u == "tufs" or "学科区分なし" in dep or all(re.match(r"(学門|学系)", r["department"]) for r in fr):
        # 学科より大きい募集単位（慶應理工の学門、早稲田基幹理工の学系など）: 学部内の単位を並べる
        return {"level": "faculty", "label": f"{fr[0]['faculty']}（入試は {'・'.join(r['department'] for r in fr)} の単位で募集）",
                "methods": None, "groups": [{"label": r["department"], "methods": _slim(r["methods"])} for r in fr],
                "source_url": su["url"]}
    else:
        return None
    r0 = pick[0]
    res = {"level": lv, "label": f"{r0['faculty']} {r0['department']}".strip(), "methods": _slim(r0["methods"]),
           "source_url": su["url"]}
    if len(pick) > 1:
        res["label"] += f" ほか（{'・'.join(x['department'] for x in pick[1:])}も同じ学科の専攻）"
    return res

def nfac(s):
    s = unicodedata.normalize("NFKC", s or "").replace(" ", "")
    if s.startswith("情報理工(") and s.endswith("学域"):
        return s
    s = re.sub(r"\(([^)]*第二部[^)]*)\)", r"\1", s)        # 理(第二部)学部 → 理第二部学部
    s = re.sub(r"\([^)]*\)", "", s)                          # (フレックス)(GIS)(仮称) など
    s = s.replace("第一部", "")
    s = re.sub(r"学部(第二部)$", r"\1", s)
    return re.sub(r"(学部|学院|学環)$", "", s)


def ndep(s):
    s = unicodedata.normalize("NFKC", s or "").replace(" ", "")
    s = re.sub(r"\([^)]*\)", "", s)
    return re.sub(r"(学科|専攻|課程|コース|専修|学系|学類|類)$", "", s)


def find_fac(d, fac):
    t = nfac(fac)
    for k in d:
        if nfac(k) == t:
            return k
    return None


def dep_match(keys, dep):
    """学科名の一致。Kei-Net は「教育－教育学」のように学科－専攻で書くことがある。"""
    t = ndep(dep)
    if not t:
        return None
    for k in keys:
        if ndep(k) == t:
            return k
    for k in keys:
        parts = [ndep(p) for p in re.split(r"[－-]", unicodedata.normalize("NFKC", k))]
        if t in parts or parts[-1] == t:
            return k
    for k in keys:
        n = ndep(k)
        if len(n) >= 2 and (n in t or t in n):
            return k
    return None


# Kei-Netのページの案内リンクが方式名として紛れ込んだもの
KEINET_NAV = {"HOME", "一緒に見られた大学", "入試お問い合わせ先", "受験対策・勉強法", "大学を探す", "大学入試情報",
              "学問情報", "所在地", "担当部署", "河合塾グループサイトのご案内", "電話番号"}


def main():
    out = {}
    stats = {"border": {}, "students": 0, "progress": 0, "selection": 0}
    for d in CAT:
        u, fac, dep = d["university"], d["faculty"], d["department"]
        catalog_key = f"{u}|{fac}|{dep}"
        if u == "uec":
            fac = "情報理工（夜間主）学域" if "夜間主" in dep else "情報理工（昼間）学域"
            dep = dep.split("・", 1)[0]
        if u == "musabi" and dep.startswith("油絵学科（"):
            dep = dep.replace("学科（", "－").removesuffix("専攻）")
        ku = K["universities"].get(u)
        if not ku:
            continue
        rec = {}
        # --- 偏差値 ---
        bf = find_fac(ku["border"], fac)
        b = None
        if bf:
            deps = ku["border"][bf]["departments"]
            units = units_for(u, dep, [x for x in deps if deps[x] is not None])
            k = dep_match([x for x in deps if deps[x] is not None], dep) if units is None else (units[0] if len(units) == 1 else None)
            # 「保健－看護学」「保健－検査技術学」のように専攻で分かれ、学科名（保健衛生学科）と一致しない場合は幅
            pre = [x for x in deps if deps[x] is not None and "－" in x
                   and len(ndep(x.split("－")[0])) >= 2 and ndep(dep).startswith(ndep(x.split("－")[0]))]
            pre = pre if units is None else units
            if k:
                b = {"value": deps[k], "level": "department", "label": f"{bf} {k}"}
            elif pre:
                vals = [deps[x] for x in pre]
                b = {"value": max(vals), "min": min(vals), "max": max(vals), "level": "department",
                     "label": f"{bf} " + "・".join(pre)}
            elif units is not None:  # 募集単位は分かっているが、値が公表されていない
                b = None
            elif ku["border"][bf]["faculty"] is not None:
                b = {"value": ku["border"][bf]["faculty"], "level": "faculty", "label": f"{bf}（学部全体）"}
            else:
                vals = [v for v in deps.values() if v is not None]
                if vals:
                    b = {"value": max(vals), "min": min(vals), "max": max(vals), "level": "faculty",
                         "label": f"{bf}（学部内の学科の幅）"}
        if b is None:
            mf = find_fac(ku["border_by_method"], fac)
            if u == "utokyo" and UTOKYO_KARUI.get(fac):
                mf = UTOKYO_KARUI[fac]
                if fac == "医学部" and "医学科" in dep:
                    mf = "理科三類"
            if u == "utokyo" and fac == "教養学部":  # 全科類から進学できる
                vals = [ku["border_by_method"][x] for x in ("文科一類", "文科二類", "文科三類", "理科一類", "理科二類")]
                b = {"value": max(v["max"] for v in vals), "min": min(v["min"] for v in vals),
                     "max": max(v["max"] for v in vals), "level": "科類", "label": "文科一〜三類・理科一〜二類（入学時の科類）"}
            elif mf and mf in ku["border_by_method"]:
                r = ku["border_by_method"][mf]
                lv = "科類" if u == "utokyo" else "faculty"
                lab = f"{mf}（入学時の科類）" if lv == "科類" else f"{mf}（入試方式別の幅）"
                b = {"value": r["max"], "min": r["min"], "max": r["max"], "level": lv, "label": lab}
        if b:
            b["source_url"] = ku["border_url"]
            rec["border"] = b
            stats["border"][b["level"]] = stats["border"].get(b["level"], 0) + 1
        # --- 学生数・男女 ---
        sf = find_fac(ku["students"], fac)
        if u == "tuat" and fac == "農学部":
            sf = "農学部（共同獣医学科）" if dep == "共同獣医学科" else "農学部（共同獣医学科以外）"
        split = {("tsukuba", "医学群"): lambda: "医学類" if dep == "医学類" else "医学類以外",
                 ("chiba", "薬学部"): lambda: dep,
                 ("gakugei", "教育学部"): lambda: "教員養成以外" if dep.startswith("教育支援専攻") else "教員養成"}.get((u, fac))
        if split:  # 学生数が学部の中で分けて載っている
            sf = f"{fac}（{split()}）"
        lv = "faculty"
        if not sf and (u, nfac(fac)) in OLD_FACULTY:
            sf = find_fac(ku["students"], OLD_FACULTY[(u, nfac(fac))] + "学部")
            lv = "旧学部"
        if sf:
            s = dict(ku["students"][sf])
            if u == "jwu" and s["male"] is None:  # 女子大学（学部は女子のみ）
                s["male"], s["female"] = 0, s["total"]
            rec["students"] = {**s, "level": lv, "label": sf + ("（改組前）" if lv == "旧学部" else ""),
                               "year": ku["students_year"], "source_url": ku["students_url"]}
            stats["students"] += 1
        # 大学公式の学部別男女（Kei-Netに男女が無い大学を補う。公式を優先）
        off = OFFICIAL_STUDENTS.get((u, fac))
        if off:
            rec["students"] = {**off, "level": "faculty", "label": fac + "（大学公式）"}
            stats["students"] += 0 if sf else 1
        # --- 進路（大学院等への進学） ---
        pk = [k for k in ku["progress"] if nfac(k) == nfac(fac)]
        sub = [k for k in ku["progress"] if k.startswith(fac + "（")]
        row, label, lv = None, None, "faculty"
        if sub:  # 東大・科学大のように学部（学科）で分かれている
            k = dep_match([re.search(r"（(.*)）", x).group(1) for x in sub], dep)
            if k:
                key = f"{fac}（{k}）"
                row, label, lv = ku["progress"][key][0], key, "department"
        if row is None and pk:
            rows = ku["progress"][pk[0]]
            named = [r for r in rows if r["department"]]
            k = dep_match([r["department"] for r in named], dep) if named else None
            if k:
                row = next(r for r in named if r["department"] == k)
                label, lv = f"{pk[0]} {k}", "department"
            else:
                tot = {f: sum((r[f] or 0) for r in rows) for f in ("graduates", "further_study", "employed", "other")}
                row, label = tot, pk[0] + "（学部全体）"
        if row is None and (u, nfac(fac)) in OLD_FACULTY:
            o = OLD_FACULTY[(u, nfac(fac))]
            pk = [k for k in ku["progress"] if nfac(k) == o]
            if pk:
                rows = ku["progress"][pk[0]]
                row = {f: sum((r[f] or 0) for r in rows) for f in ("graduates", "further_study", "employed", "other")}
                label, lv = pk[0] + "（改組前）", "旧学部"
        if row and row.get("graduates") and row.get("further_study") is not None:  # 進学者数が空欄なら出さない
            rec["progress"] = {
                "graduates": row["graduates"], "further_study": row["further_study"], "employed": row["employed"],
                "rate": round(100 * (row["further_study"] or 0) / row["graduates"], 1),
                "level": lv, "label": label, "year": ku["progress_year"], "source_url": ku["progress_url"]}
            stats["progress"] += 1
        # --- 選抜型入試（総合型・公募推薦） ---
        sel = {}
        for kind in ("ao", "rec"):
            items = [x for x in ku[kind] if nfac(x["faculty"]) == nfac(fac) and x["program"] not in KEINET_NAV]
            if not items:
                continue
            named = [x for x in items if x["department"]]
            names = sorted({x["department"] for x in named})
            units = units_for(u, dep, names)
            k = dep_match(names, dep) if named and units is None else None
            if units is not None:
                pick = [x for x in named if x["department"] in units]
            elif u == "ocha" and dep in ("芸術・表現行動学科", "人間社会科学科"):
                pick = [x for x in items if not x["department"] or x["department"].startswith(dep[:2])]
            elif u == "tufs":
                pick = items
            elif k:
                pick = [x for x in named if x["department"] == k]
            elif len({x["department"] for x in named}) == 1 and len(named) == len(items):
                pick = named  # 学部に学科が1つだけ（ICUのメジャーなど）
            else:
                pick = [x for x in items if not x["department"]] or []
            if u in ("chiba", "ynu"):  # 方式名の下に並ぶ募集単位の名前（国語科、数学など）は方式ではない
                pick = [x for x in pick if re.search(r"型|選抜|入試|特進", x["program"])]
            sel[kind] = sorted({x["program"] for x in pick})
        rec["selection"] = {"ao": sel.get("ao", []), "rec": sel.get("rec", []),
                            "source_url": ku.get("ao_url") or ku.get("rec_url"),
                            "rec_url": ku.get("rec_url"), "ao_url": ku.get("ao_url")}
        if sel.get("ao") or sel.get("rec"):
            stats["selection"] += 1
        # --- 一般選抜の方式と科目 ---
        sj = subjects_for(u, fac, dep)
        if sj:
            rec["subjects"] = sj
            stats["subjects"] = stats.get("subjects", 0) + 1
        # --- 就職先の業種分布（学部単位。scripts/employment_build.py） ---
        eu = EMP.get(u, {})
        ef = find_fac(eu, "情報理工学域" if u == "uec" else fac)
        if u == "gakugei":  # 教員養成と、それ以外（教育支援課程）が分かれて載っている
            ef = "教育学部（教員養成以外）" if dep.startswith("教育支援専攻") else "教育学部（教員養成）"
        lv = "faculty"
        if not ef and "全学" in eu:
            ef, lv = "全学", "university"
        if f"{fac}|{dep}" in eu:  # 学科単位の値（日本女子など）
            ef, lv = f"{fac}|{dep}", "department"
        if not ef and (u, nfac(fac)) in OLD_FACULTY:
            ef = find_fac(eu, OLD_FACULTY[(u, nfac(fac))] + "学部")
            lv = "旧学部"
        if ef:
            e = eu[ef]
            rec["employment"] = {"categories": e["categories"], "total": e["total"], "unit": e["unit"],
                                 "top5_only": e["top5_only"], "year": e["year"], "note": e["note"],
                                 "label": e.get("label") or ef + ("（改組前）" if lv == "旧学部" else ""), "level": lv,
                                 "source_url": e["url"]}
            if lv == "university" and e["unit"] == "share":
                rec["employment"]["original"] = e["items"]
            stats["employment"] = stats.get("employment", 0) + 1
        out[catalog_key] = rec
    meta = {"source": K["_meta"]["source"], "retrieved": K["_meta"]["retrieved"], "notes": K["_meta"]["notes"],
            "stats": stats, "departments": len(out)}
    json.dump({"_meta": meta, "departments": out},
              open(os.path.join(ROOT, "data/admissions/by-department.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False), len(out))


if __name__ == "__main__":
    main()
