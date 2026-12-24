"""大学ごとに、どの工程が済んで何が残っているかを一覧にする。大学を追加したときの作業リストになる。

使い方:
  python3 scripts/university_status.py            全大学の要約
  python3 scripts/university_status.py kaiyodai   1校の詳細（足りない学科名まで出す）
  python3 scripts/university_status.py --thin     中身の概念（履修形式を除く）が2つ以下の学科。カリキュラムを厚くする候補
  python3 scripts/university_status.py --accept   いまの欠けを「承知している欠け」として data/known-gaps.json に記録

「欠け」は、data/known-gaps.json に理由つきで記録したものと、そうでない（これから埋める）ものを分けて出す。
check_catalog.py は、記録にない欠けがあると止まる。値は推測で埋めず、理由を書いて記録する。
先に scripts/publish_data.sh --no-check を実行し、一覧（data/export/catalog.json）を最新にしておく。
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAPS = ROOT / "data/known-gaps.json"
ITEMS = {  # 項目: 工程の番号と名前
    "keinet_code": "1 登録: Kei-Netの大学コード", "kaken_names": "1 登録: KAKENの機関名", "faculty_page": "1 登録: 学部ページのURL",
    "border": "2 基礎データ: 偏差値", "subjects": "2 基礎データ: 一般選抜の科目", "students": "2 基礎データ: 学生数",
    "progress": "2 基礎データ: 進学率", "employment": "2 基礎データ: 就職先業種", "kaken": "2 基礎データ: 科研費",
    "curriculum": "3 カリキュラム: 未取得", "source_url": "3 カリキュラム: 出典URL",
    "glossary": "4 解説・強み: 未記入の概念", "kaken_code": "4 解説・強み: 小区分が未判定の概念",
    "explore": "5 関心占い: 束ね方が未判定の概念",
}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def find_gaps():
    """{大学id: {項目: [足りない学科・概念]}}"""
    cat, unis = load("data/export/catalog.json"), load("data/universities.json")["universities"]
    kaken = load("data/research/kaken-by-university.json")["universities"]
    reviewed = set(load("scripts/explore-baseline.json")["reviewed"])
    with open(ROOT / "data/taxonomy/concept-kaken-overrides.csv", encoding="utf-8") as f:
        coded = {f'{r["group_id"]}/{r["concept"]}' for r in csv.DictReader(f)}
    out = {u["id"]: {} for u in unis}

    def add(uid, item, what):
        lst = out[uid].setdefault(item, [])
        if what not in lst:
            lst.append(what)

    for u in unis:
        for k in ("keinet_code", "kaken_names"):
            if not u.get(k):
                add(u["id"], k, u["name"])
        if u["id"] not in kaken:
            add(u["id"], "kaken", u["name"])
    for d in cat["departments"]:
        uid, g, name = d["university"], d["group_id"], f'{d["faculty"]} {d["department"]}'
        a = d["admissions"] or {}
        for k in ("border", "students", "progress", "subjects", "employment"):
            if not a.get(k):
                add(uid, k, name)
        for k in ("faculty_page", "source_url"):
            if not d[k]:
                add(uid, k, name)
        if d["status"] == "no_data":
            add(uid, "curriculum", name)
        for t in {t for k in ("group_base", "features", "weak_features", "shared_with_some") for t in d[k]}:
            e, cid = cat["glossary"][g].get(t, {}), f"{g}/{t}"
            if not all(e.get(k) for k in ("label", "explanation", "social")) or not 2 <= len(e.get("strengths") or []) <= 3:
                add(uid, "glossary", cid)
            if cid not in coded:
                add(uid, "kaken_code", cid)
            if cid not in reviewed:
                add(uid, "explore", cid)
    return out


def known():
    return json.loads(GAPS.read_text(encoding="utf-8"))["gaps"] if GAPS.exists() else {}


def new_gaps(gaps, accepted):
    """記録にない欠け"""
    return {u: r for u, items in gaps.items()
            if (r := {k: n for k, v in items.items()
                      if (n := [x for x in v if x not in accepted.get(u, {}).get(k, {}).get("items", [])])})}


def thin_departments(limit=2):
    """中身の概念が limit 件以下の学科。小区分コードが空の概念（ゼミ・卒論・コース選択など）は履修形式とみなして数えない。"""
    with open(ROOT / "data/taxonomy/concept-kaken-overrides.csv", encoding="utf-8") as f:
        subject = {(r["group_id"], r["concept"]) for r in csv.DictReader(f) if r["codes"]}
    out = []
    for d in load("data/export/catalog.json")["departments"]:
        ids = {c for k in ("group_base", "features", "weak_features", "shared_with_some") for c in d[k]}
        n = sum((d["group_id"], c) in subject for c in ids)
        if n <= limit:
            out.append((d["group_id"], d["university"], d["department"], n, len(ids) - n))
    return sorted(out)


def main():
    args = sys.argv[1:]
    if args == ["--thin"]:
        rows = thin_departments()
        print(f"中身の概念が2つ以下: {len(rows)}学科")
        for g, u, dep, n, form in rows:
            print(f"  {g:32}{u:12}{dep}  中身{n}・履修形式{form}")
        return
    gaps, accepted = find_gaps(), known()
    todo = new_gaps(gaps, accepted)
    if args == ["--accept"]:
        must = {"keinet_code", "kaken_names", "glossary", "kaken_code", "explore"}  # 手元で必ず埋められるものは記録させない
        out = {}
        for u, items in gaps.items():
            for k, v in items.items():
                if k in must:
                    print(f"記録しません（埋めてください）: {u} {ITEMS[k]} {len(v)}件")
                    continue
                reason = accepted.get(u, {}).get(k, {}).get("reason")
                if not reason:
                    print(f"理由を書いてください: {u} {k}")
                out.setdefault(u, {})[k] = {"reason": reason, "items": sorted(v)}
        GAPS.write_text(json.dumps({"_meta": {
            "description": "公式資料で確認できず、空欄のままと承知している項目と理由。scripts/university_status.py --accept で更新し、reason は手で書く。"},
            "gaps": out}, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    names = {u["id"]: u["name"] for u in load("data/universities.json")["universities"]}
    if args and args[0] not in names:
        sys.exit(f"未登録: {args[0]}（登録は scripts/university_add.py）")
    if args:
        uid = args[0]
        rows = [d for d in load("data/export/catalog.json")["departments"] if d["university"] == uid]
        weak = [d["department"] for d in rows if d["status"] == "weak_only"]
        print(f"{names[uid]}: {len(rows)}学科、必修を確認できず専門領域・授業例だけの学科 {len(weak)}")
        for k, label in ITEMS.items():
            n, all_ = todo.get(uid, {}).get(k, []), gaps[uid].get(k, [])
            why = accepted.get(uid, {}).get(k, {}).get("reason")
            print(f"{'○' if n else '✓'} {label}" + (f": 残り{len(n)}件" if n else "") + (f"（承知している欠け{len(all_)-len(n)}件: {why}）" if len(all_) > len(n) else ""))
            for x in n:
                print("    -", x)
        return
    for uid, name in names.items():
        t = todo.get(uid, {})
        print(f"{'○' if t else '✓'} {uid:13}{name}  " + ("、".join(f"{ITEMS[k].split(': ')[1]} {len(v)}" for k, v in t.items()) or "残りなし")
              + f"（承知している欠け {sum(len(v) for v in gaps[uid].values()) - sum(len(v) for v in t.values())}）")


if __name__ == "__main__":
    main()
