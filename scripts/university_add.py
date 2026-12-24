"""大学（または学部・学科）を登録する。入力はJSON 1つ。何度実行しても同じ結果になる。

使い方:
  python3 scripts/university_add.py --template > /tmp/new.json   記入用のひな形を出す
  python3 scripts/university_add.py /tmp/new.json --dry-run      検査だけ
  python3 scripts/university_add.py /tmp/new.json                登録する

書き込み先:
- data/universities.json          大学・学部・学科の一覧と大学ごとの設定
- data/department-groups.json     学科 → 37グループの対応
- data/curriculum/{group}.json    対応したグループに学科の空の枠（curriculum_init.py）
登録済みの大学idを渡すと、無い学部・学科だけを足す（既存の値は変えない）。
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNIS, MAP = ROOT / "data/universities.json", ROOT / "data/department-groups.json"
TEMPLATE = {
    "id": "英小文字の短いid（例 kaiyodai）", "name": "大学の正式名称", "type": "national / private / public",
    "keinet_code": "Kei-Netの4桁コード（keinet_fetch.py --find で調べる）",
    "kaken_names": ["KAKENの機関名（統合前の旧名も並べる）"],
    "homepage": "https://…", "faculty_list_source": "学部一覧を確認した公式ページ", "note": None,
    "faculties": [{"name": "学部名", "url": "学部の公式ページ", "departments_source": "学科一覧を確認した公式ページ",
                   "departments": [{"name": "学科名", "group": "data/groups.json の id"}]}],
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(new, known, groups):
    errs = [f"{k} が空" for k in ("id", "name") if not new.get(k)]
    if new.get("id") not in known:
        errs += [f"{k} が空" for k in ("type", "keinet_code", "kaken_names", "homepage", "faculty_list_source") if not new.get(k)]
        if new.get("type") not in ("national", "private", "public"):
            errs.append("type は national / private / public のどれか")
        if not (new.get("id") or "").isascii() or not (new.get("id") or "").isalnum():
            errs.append("id は英数字だけ")
        if new.get("name") in {u["name"] for u in known.values()}:
            errs.append(f"{new['name']} は別のidで登録済み")
    elif known[new["id"]]["name"] != new.get("name"):
        errs.append(f"id {new['id']} は {known[new['id']]['name']} が使用中")
    seen = set()
    for f in new.get("faculties", []):
        if not f.get("url") or not f.get("departments_source"):
            errs.append(f"{f.get('name')}: url / departments_source が空")
        for d in f.get("departments", []):
            key = (f["name"], d["name"])
            if key in seen:
                errs.append(f"{key}: 重複")
            seen.add(key)
            if d.get("group") not in groups:
                errs.append(f"{key}: group {d.get('group')} が data/groups.json にない")
    return errs + ([] if seen else ["学科が1つもない"])


def main():
    if "--template" in sys.argv:
        return print(json.dumps(TEMPLATE, ensure_ascii=False, indent=2))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    new, unis, rows = load(Path(args[0])), load(UNIS), load(MAP)
    groups = {g["id"]: g for g in load(ROOT / "data/groups.json")["groups"]}
    known = {u["id"]: u for u in unis["universities"]}
    errs = check(new, known, groups)
    if errs:
        sys.exit("\n".join("NG " + e for e in errs))

    today = date.today().isoformat()
    u = known.get(new["id"])
    if u is None:
        u = {k: new.get(k) for k in ("id", "name", "type", "keinet_code", "kaken_names", "homepage", "faculty_list_source")}
        u.update(retrieved=today, note=new.get("note"), faculties=[], display_order=len(known) + 1)
        unis["universities"].append(u)
    have, touched, added = {(r["univ"], r["faculty"], r["dept"]) for r in rows}, set(), 0
    for f in new["faculties"]:
        fac = next((x for x in u["faculties"] if x["name"] == f["name"]), None)
        if fac is None:
            fac = {"name": f["name"], "url": f["url"], "departments": [], "departments_source": f["departments_source"],
                   **{k: f[k] for k in ("unit", "unit_note") if f.get(k)}}
            u["faculties"].append(fac)
        fac["departments"] = fac["departments"] or []
        for d in f["departments"]:
            if d["name"] not in fac["departments"]:
                fac["departments"].append(d["name"])
            if (u["name"], f["name"], d["name"]) not in have:
                g = groups[d["group"]]
                rows.append({"univ": u["name"], "faculty": f["name"], "dept": d["name"],
                             "group": g["name"], "major": g["major"], "group_id": g["id"]})
                touched.add(g["id"])
                added += 1
    print(f"{u['name']}: 学科を {added} 件追加、グループ {len(touched)} 件（{', '.join(sorted(touched))}）")
    if "--dry-run" in sys.argv:
        return
    UNIS.write_text(json.dumps(unis, ensure_ascii=False, indent=2), encoding="utf-8")
    MAP.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in sorted(touched):
        subprocess.run([sys.executable, str(ROOT / "scripts/curriculum_init.py"), g], check=True)


if __name__ == "__main__":
    main()
