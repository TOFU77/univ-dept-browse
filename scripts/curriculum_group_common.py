"""学部共通の特色: その分野（グループ）でどういう学問を学ぶのかを、3〜5個の概念で示す。

1. グループ内で、学科の概念（必修 tags・科目群 core_tags・弱い weak_tags）を数え、3割以上の学科に出るものを候補にする。
2. 学び方の形式（ゼミ必修・卒業研究など、科研費の小区分を付けていない概念）と、外国語の必修単位（外国語系の分野を除く）は除く。学問の中身だけを残す。
   3個に満たない分野は、2割以上（2学科以上）の概念で補う。それでも足りない分野（教養学部など、学び方そのものが分野の性格になっているもの）は、
   ゼミ・卒業論文以外の学び方の形式で補う。
3. 候補の科研費 中区分が、他のグループの学科でどれだけ出るかを見て、他分野ではあまり学ばないもの（特化度が高いもの）を優先する。
   並べ方: 特化度（グループ内の割合 ÷ 全体での割合）× グループ内の割合 の大きい順に最大5個。
出力: data/curriculum/group-common.json
"""
import collections
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
LINKS = J("data/taxonomy/concept-kaken.json")["links"]
NODES = J("data/taxonomy/kakenhi_full_tree.json")["nodes"]
GROUPS = {g["id"]: g for g in J("data/groups.json")["groups"]}
S2M = {}
for v in NODES.values():
    if v.get("level") == 3:
        for pid in v.get("parent_ids", []):
            if NODES.get(pid, {}).get("level") == 2:
                S2M.setdefault(v["code"], NODES[pid]["code"])

data = {}
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.json"))):
    gid = os.path.basename(f)[:-5]
    if gid in GROUPS:
        data[gid] = json.load(open(f, encoding="utf-8"))

def concepts(x):
    return set((x.get("tags") or []) + (x.get("core_tags") or []) + (x.get("weak_tags") or []))

# 全学科での中区分の出現率
N = 0
mid_df = collections.Counter()
for gid, d in data.items():
    for x in d["departments"]:
        cs = concepts(x)
        if not cs:
            continue
        N += 1
        mid_df.update({S2M.get(l["code"], l["code"][:2]) for t in cs for l in LINKS.get(f"{gid}/{t}", [])})

out = {}
for gid, d in data.items():
    deps = [x for x in d["departments"] if concepts(x)]
    n = len(deps)
    if not n:
        continue
    cnt = collections.Counter(t for x in deps for t in concepts(x))
    def lang_req(t):
        return gid not in ("foreign-languages", "liberal-arts-interdisciplinary") and any(w in t for w in ("english", "two-languages", "language-required", "second-language"))
    cand, extra = [], []
    for t, k in cnt.items():
        links = LINKS.get(f"{gid}/{t}", [])
        if not links or lang_req(t) or k < 2 or k / n < 0.2:
            continue
        mids = {S2M.get(l["code"], l["code"][:2]) for l in links}
        overall = max(mid_df[m] for m in mids) / N
        share = k / n
        (cand if share >= 0.3 else extra).append((share * min(share / max(overall, 1e-6), 20), t, k))
    cand.sort(reverse=True)
    extra.sort(reverse=True)
    if len(cand) < 3:
        cand += extra[: 3 - len(cand)]
    if len(cand) < 3:
        fmt = [(k, t, k) for t, k in cnt.items() if not LINKS.get(f"{gid}/{t}") and k >= 2 and not lang_req(t)
               and not any(w in t for w in ("seminar", "thesis", "studio-final", "courses", "tracks")) and t not in {c[1] for c in cand}]
        cand += sorted(fmt, reverse=True)[: 3 - len(cand)]
    out[gid] = {"departments": n, "common": [{"concept": t, "label": d["concepts"][t], "departments_with_it": k, "share": round(k / n, 2)}
                                            for _, t, k in cand[:5]]}
json.dump({"_meta": {"generated_by": "scripts/curriculum_group_common.py",
                     "note": "グループ内3割以上の学科に出る学問の概念（形式は除く）を、他分野での珍しさで並べて最大5個"},
           "groups": out}, open(os.path.join(ROOT, "data/curriculum/group-common.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for g, v in out.items():
    print(g, [f'{c["label"][:12]}({c["departments_with_it"]}/{v["departments"]})' for c in v["common"]])
