"""概念（data/curriculum/concept-glossary.csv）→ 科研費 小区分 の自動対応づけ。

LLMを使わず、文字の重なり（2文字の組）で点数をつける。
- 候補はまず、グループに対応する中区分（data/research/kaken-to-groups.json）の小区分。
- グループ外でも点数が高ければ候補に入れる（系統樹を跨ぐ従兄弟のため）。
- どこにも当たらない概念は、グループの代表中区分に「推定（弱）」で付ける。
出力: data/taxonomy/concept-kaken.json  {"links": {"group/concept": [{"code","score","how"}]}}
人手で直すときは data/taxonomy/concept-kaken-overrides.csv（group_id,concept,codes）に書く。codesは;区切り。
"""
import csv, json, re, os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

tree = json.load(open(P("data/taxonomy/kakenhi_full_tree.json"), encoding="utf-8"))["nodes"]
minors = {n["code"]: n for n in tree.values() if n.get("level") == 3}
g2mid = {}
for mid, v in json.load(open(P("data/research/kaken-to-groups.json"), encoding="utf-8"))["map"].items():
    for g in v.get("groups", []):
        g2mid.setdefault(g, []).append(mid)

STOP = set("関連および学ならびにの論概と基礎・、（）() 入門演習実習特論")
def grams(s):
    s = re.sub(r"(関連|および|ならびに|入門|演習|実習|基礎|概論|特論|総論|論|学)", " ", s)
    toks = [t for t in re.split(r"[・、／/（）()\s,]+", s) if t]
    g = set()
    for t in toks:
        if len(t) == 1:
            if t not in STOP: g.add(t)
        for i in range(len(t) - 1):
            g.add(t[i:i + 2])
    return g

mg = {c: grams(n["name"]) for c, n in minors.items()}
def mids_of(code):
    return [p[2:] for p in minors[code]["parent_ids"]]

def score(label, code):
    a, b = grams(label), mg[code]
    if not a or not b: return 0.0
    common = a & b
    if not any(len(x) == 2 for x in common):  # 1文字だけの一致（「理」など）は数えない
        return 0.0
    inter = len(common)
    return inter / min(len(a), len(b)) if inter else 0.0

# 学び方の形式（演習・ゼミ・卒業研究など）は分野ではないので付けない（scripts/build_links.py と同じ考え方）
NOT_FIELD = re.compile(r"演習|ゼミ|卒業|輪講|ワークショップ|プロジェクト|実習|インターン|留学|英語で|少人数|アカデミック|リーダーシップ|キャリア|必修$|セミナー")

overrides = {}
op = P("data/taxonomy/concept-kaken-overrides.csv")
if os.path.exists(op):
    for r in csv.DictReader(open(op, encoding="utf-8-sig")):
        overrides[(r["group_id"], r["concept"])] = [c for c in r["codes"].split(";") if c]

links, stats = {}, {"override": 0, "match": 0, "cross": 0, "fallback": 0, "none": 0, "format": 0}
for r in csv.DictReader(open(P("data/curriculum/concept-glossary.csv"), encoding="utf-8-sig")):
    g, c, label = r["group_id"], r["concept"], r["label"]
    key = f"{g}/{c}"
    if (g, c) in overrides:
        links[key] = [{"code": x, "score": 1.0, "how": "manual"} for x in overrides[(g, c)]]
        stats["override"] += 1; continue
    home = set(g2mid.get(g, []))
    if NOT_FIELD.search(label):
        links[key] = []; stats["format"] += 1; continue
    cand = []
    for code in minors:
        s = score(label, code)
        inhome = bool(home & set(mids_of(code)))
        if inhome and s >= 0.34:
            cand.append({"code": code, "score": round(s, 2), "how": "match"})
        elif not inhome and s >= 0.67:
            cand.append({"code": code, "score": round(s * 0.9, 2), "how": "cross"})
    cand.sort(key=lambda x: -x["score"])
    cand = cand[:3]
    if cand:
        stats["cross" if all(x["how"] == "cross" for x in cand) else "match"] += 1
    else:
        # 小区分が決まらないものは、グループの中区分（枝）にだけ付ける
        if home:
            cand = [{"mid": m, "score": 0.0, "how": "group"} for m in sorted(home)]
            stats["fallback"] += 1
        else:
            stats["none"] += 1
    links[key] = cand

out = {"_meta": {"description": "概念→科研費小区分の対応。2026-12-20に全622概念を人手（Claude）で付け直し、overrides.csv に保存（how=manual、空＝学び方の形式でつながない）。自動対応（文字の重なり。how=match:グループ内一致, cross:グループ外の強い一致, group:小区分不明でグループの中区分(mid)だけ, 学び方の形式は空, manual:人手）。要レビュー。",
                 "generated_by": "scripts/concept_kaken_map.py", "retrieved": str(date.today()), "stats": stats},
       "links": links}
json.dump(out, open(P("data/taxonomy/concept-kaken.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(stats)
