"""収集済みの Kei-Net データから大学の表示順を更新する。"""
import json
from pathlib import Path
from statistics import median


def score(entry):
    # 方式別の範囲から代表値を推測せず、単一値だけを補完に使う。
    methods = {k: v["min"] for k, v in entry["border_by_method"].items()
               if v["min"] is not None and v["min"] == v["max"]}
    values = []
    for name, faculty in entry["border"].items():
        ranks = [v for v in faculty["departments"].values() if v is not None]
        if ranks:
            values.extend(ranks)
        elif faculty["faculty"] is not None:
            values.append(faculty["faculty"])
        elif name in methods:
            values.append(methods[name])
    # 東大のように学部とは別の募集単位（科類）だけに値がある場合
    return median(values or list(methods.values()))


def ordered(universities):
    entries = json.loads(Path("data/admissions/keinet.json").read_text(encoding="utf-8"))["universities"]
    return sorted(universities, key=lambda u: (-score(entries[u["id"]]), u.get("display_order", 999)))


if __name__ == "__main__":
    path = Path("data/universities.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    for rank, university in enumerate(ordered(data["universities"]), 1):
        university["display_order"] = rank
        print(rank, university["name"])
    data["_meta"]["display_order"] = "Kei-Netの学部学科ランク等の中央値が高い順。同値は従来順。集計は scripts/university_order.py を参照。"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
