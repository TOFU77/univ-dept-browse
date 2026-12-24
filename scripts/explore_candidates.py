"""関心占いで、新しい概念を既存のカードに束ねる候補を並べる（決めるのは人。基準は notes/explore-folding.md）。

使い方:
  python3 scripts/explore_candidates.py                       まだ判定していない概念すべて
  python3 scripts/explore_candidates.py sports-health/sports-analytics ...   指定した概念
内容の近さ = 名前と解説の文字の重なり ＋ 科研費の小区分の一致。共通の強みが2つ未満の相手は「束ねない」と出す。
判定を docs/explore/curriculum-topics.json に書いたら、node scripts/check_explore.cjs --update で判定済みになる。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def grams(s):
    s = re.sub(r"[、。・（）()「」／\s]|学ぶ|学びます|について|する|します|基礎|入門", " ", s)
    return {w[i:i + 2] for w in s.split() for i in range(len(w) - 1) if not re.fullmatch(r"[ぁ-ん]{2}", w[i:i + 2])}


def overlap(a, b):
    return len(a & b) / min(len(a), len(b)) if a and b else 0


cat = load("data/export/catalog.json")
spec = load("docs/explore/curriculum-topics.json")
links = load("data/taxonomy/concept-kaken.json")["links"]
reviewed = set(load("scripts/explore-baseline.json")["reviewed"])
gname = {d["group_id"]: d["group_name"] for d in cat["departments"]}
con = {f"{g}/{c}": e for g, m in cat["glossary"].items() for c, e in m.items()}

parent = {m: t["id"] for t in spec["topics"] for m in t["members"]}
card_of = {m: g["label"] for g in spec["displayGroups"] for m in g["members"]}
topic = {t["id"]: t for t in spec["topics"]}
skip = set(spec["excludeFromFeed"])
info = {c: (grams(e["label"]), grams((e["explanation"] or "") + (e["social"] or "")),
            {x["code"] for x in links.get(c, []) if x.get("code")}, set(e["strengths"])) for c, e in con.items()}


def card(c):
    """概念 → 画面のカードの名前と、束ね先の書き方"""
    t = parent.get(c)
    if t:
        return card_of.get(t, topic[t]["label"]), t
    return card_of.get(c, con[c]["label"]), c


args = sys.argv[1:]
if bad := [c for c in args if c not in con]:
    sys.exit("概念がない: " + ", ".join(bad))
targets = args or [c for c in con if c not in reviewed]
if not targets:
    print("未判定の概念はありません")
for c in targets:
    if c.split("/")[1] in skip:
        print(f"\n■ {c} {con[c]['label']}: 履修の形式なので占いには出ない（判定不要）")
        continue
    a = info[c]
    print(f"\n■ {c} {con[c]['label']}（{gname.get(c.split('/')[0])}）強み: {', '.join(con[c]['strengths'])}")
    if c in parent:
        print("  登録済みのテーマ:", card(c)[0])
    if not a[3]:
        print('  先に用語解説・強み・小区分を記入する（notes/glossary-standards.md）')
        continue
    seen, n = {card(c)}, 0
    scored = sorted(((2 * overlap(a[0], b[0]) + overlap(a[1], b[1]) + (0.5 if a[2] & b[2] else 0), o)
                     for o, b in info.items() if o != c and o.split("/")[1] not in skip), reverse=True)
    for s, o in scored:
        k = card(o)
        if k in seen:
            continue
        seen.add(k)
        # displayGroups は束ね先の代表（テーマなら topic の上位3強み）と2つ以上共通が必要。ここでは元の概念どうしで見る
        both = sorted(a[3] & info[o][3])
        print(f"  {s:.2f} {'候補　　' if len(both) >= 2 else '束ねない'} {k[0]}  [{k[1]}]  元={o} 共通の強み{len(both)}: {', '.join(both)}")
        n += 1
        if n == 6:
            break
