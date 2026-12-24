"""data/department-groups.json から notes/department-groups.md（37グループと所属学科の一覧）を作る。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


rows, groups = load("data/department-groups.json"), load("data/groups.json")["groups"]
order = {u["name"]: u["display_order"] for u in load("data/universities.json")["universities"]}
used = [g for g in groups if any(r["group_id"] == g["id"] for r in rows)]
out = ["# 学科のグループ分け", "",
       f"対象{len(order)}校の{len(rows)}学科を、学ぶ内容が近いもの同士で{len(used)}グループにまとめた一覧。"
       "大分類は文部科学省「学校基本調査」の学科系統分類に合わせた。`scripts/department_groups_report.py` で生成（直接編集しない）。", ""]
major = None
for g in used:
    if g["major"] != major:
        major = g["major"]
        out += [f"## {major}", ""]
    mine = sorted((r for r in rows if r["group_id"] == g["id"]), key=lambda r: order[r["univ"]])
    out += [f"### {g['name']} `{g['id']}`（{len(mine)}）",
            "、".join(f"{r['univ'].removesuffix('大学')}（{r['faculty']}" + (f"／{r['dept']}" if r["dept"] != r["faculty"] else "") + "）" for r in mine), ""]
(ROOT / "notes/department-groups.md").write_text("\n".join(out), encoding="utf-8")
