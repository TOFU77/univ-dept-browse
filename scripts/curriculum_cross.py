"""学部を跨いだ特色（他分野と比べて珍しい要素）を数える。

共通のものさしは、各概念に付けた科研費の小区分（data/taxonomy/concept-kaken.json）。
1. 学科の概念（必修 tags・科目群 core_tags・弱い weak_tags）を小区分 → 中区分に置き換える。
2. グループの「本拠地」の中区分（groups.json の kaken_mid と、グループ内の4割以上の学科に出る中区分）を除く。
3. 残った中区分を、全学科の中で出てくる学科数が少ない順に並べ、最大3件を「学部を跨いだ特色」とする。
出力: data/curriculum/cross-features.json（キー: university|faculty|department）
"""
import collections
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
LINKS = J("data/taxonomy/concept-kaken.json")["links"]
NODES = J("data/taxonomy/kakenhi_full_tree.json")["nodes"]
MID = {v["code"]: v["name"].replace("およびその関連分野", "") for v in NODES.values() if v.get("level") == 2}
GROUPS = {g["id"]: g for g in J("data/groups.json")["groups"]}
# 小区分コード → 所属する中区分コード（80010 地域研究 のように番号の頭が中区分と違うものがあるので木からたどる）
S2M = {}
for v in NODES.values():
    if v.get("level") == 3:
        for pid in v.get("parent_ids", []):
            if NODES.get(pid, {}).get("level") == 2:
                S2M.setdefault(v["code"], NODES[pid]["code"])

deps = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.json"))):
    gid = os.path.basename(f)[:-5]
    if gid.endswith(".features") or gid not in GROUPS:
        continue
    d = json.load(open(f, encoding="utf-8"))
    for x in d["departments"]:
        tags = list(dict.fromkeys((x.get("tags") or []) + (x.get("core_tags") or []) + (x.get("weak_tags") or [])))
        mids = {}
        for t in tags:
            for l in LINKS.get(f"{gid}/{t}", []):
                mids.setdefault(S2M.get(l["code"], l["code"][:2]), []).append(t)
        deps.append((gid, x, mids, d["concepts"]))

df = collections.Counter(m for _, _, mids, _ in deps for m in mids)
gcount = collections.Counter(g for g, *_ in deps)
gmid = collections.defaultdict(collections.Counter)
for g, _, mids, _ in deps:
    gmid[g].update(mids.keys())

out = {}
for g, x, mids, C in deps:
    home = {GROUPS[g].get("kaken_mid")} | {m for m, k in gmid[g].items() if k / gcount[g] >= 0.4}
    cand = sorted(((df[m], m) for m in mids if m not in home))[:3]
    if cand:
        out[f'{x["university"]}|{x["faculty"]}|{x["department"]}'] = [
            {"field": MID.get(m, m), "kaken_mid": m, "departments_with_field": n,
             "concepts": [{"concept": t, "label": C[t]} for t in dict.fromkeys(mids[m])]} for n, m in cand]
json.dump({"_meta": {"generated_by": "scripts/curriculum_cross.py", "departments": len(deps), "with_cross": len(out),
                     "note": "本拠地の中区分を除き、全学科で珍しい中区分の順に最大3件"}, "departments": out},
          open(os.path.join(ROOT, "data/curriculum/cross-features.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(deps), "departments,", len(out), "with cross features")
