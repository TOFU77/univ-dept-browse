"""各学科の「入口」リンクを作る（公式ページと公的データベースへ）。

このアプリは入口で、学科の魅力は大学自身のページで伝える、という方針（12/20 ユーザー）による。
出力 data/links/department-links.json（学科ごと）:
- faculty_page:   学部の公式ページ（data/universities.json）
- curriculum:     必修を確認した公式資料（data/curriculum/{group}.json の source_url）
- researchers:    その大学で、学科の特色の概念を研究している研究者・研究室を探すKAKEN検索
                  （科研費データベース。全大学を同じ基準で扱う公的データ）
- syllabus:       未設定（大学ごとのシラバス検索の入口は今後追加）
"""
import glob, json, os, re, urllib.parse, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
KAKEN_NAME = {"isct": "東京科学大学"}

unis = {u["id"]: u for u in J("data/universities.json")["universities"]}
fac_url = {(u["id"], f["name"]): f.get("url") for u in unis.values() for f in u.get("faculties", [])}

def keyword(label):
    """概念名から検索語を作る: 括弧書きを外し、「・」「、」で区切った最初の語。"""
    t = re.sub(r"（.*?）|\(.*?\)", "", label)
    t = re.split(r"[・、／/]", t)[0].strip()
    t = re.sub(r"(が必修|を全員が学ぶ|を学ぶ|の入門|入門)$", "", t)
    return t or None

# 学び方・制度を表す概念（ゼミ、留学、コース制など）は研究分野ではないので検索語にしない
NOT_FIELD = re.compile(r"演習|ゼミ|卒業|卒論|必修|専修|専攻|コース|留学|研修|少人数|学ぶ|学生|英語で|授業|体験|実習|プロジェクト|入門|基礎|PBL|チュートリアル|クラスター|メジャー|キャリア|リーダーシップ")

def kaken(uid, kw):
    name = KAKEN_NAME.get(uid, unis[uid]["name"])
    return "https://kaken.nii.ac.jp/ja/search/?" + urllib.parse.urlencode({"qe": name, "kw": kw})

out = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.features.json"))):
    gid = os.path.basename(f)[: -len(".features.json")]
    src = {(d["university"], d["faculty"], d["department"]): d for d in J(f"data/curriculum/{gid}.json")["departments"]}
    for d in J(f"data/curriculum/{gid}.features.json")["departments"]:
        key = (d["university"], d["faculty"], d["department"])
        concepts = (d.get("features") or []) + (d.get("weak_features") or [])
        seen, res = set(), []
        for c in concepts:
            kw = keyword(c["label"])
            if kw and kw not in seen and len(kw) <= 12 and not NOT_FIELD.search(c["label"]):
                seen.add(kw); res.append({"concept": c["concept"], "label": c["label"], "keyword": kw, "url": kaken(d["university"], kw)})
        out.append({"group_id": gid, "university": d["university"], "faculty": d["faculty"], "department": d["department"],
                    "faculty_page": src.get(key, {}).get("department_url") or fac_url.get((d["university"], d["faculty"])),
                    "university_page": unis[d["university"]]["homepage"],
                    "curriculum": src.get(key, {}).get("source_url"),
                    "researchers": res, "syllabus": None})

# features.json に無い学科（データ未取得）も学部ページだけは載せる
have = {(x["university"], x["faculty"], x["department"]) for x in out}
for f in sorted(glob.glob(os.path.join(ROOT, "data/curriculum/*.json"))):
    if not os.path.isfile(f[:-5]+".features.json"): continue
    gid = os.path.basename(f)[:-5]
    for d in J(f"data/curriculum/{gid}.json")["departments"]:
        k = (d["university"], d["faculty"], d["department"])
        if k not in have:
            out.append({"group_id": gid, "university": k[0], "faculty": k[1], "department": k[2],
                        "faculty_page": fac_url.get((k[0], k[1])), "university_page": unis[k[0]]["homepage"], "curriculum": d.get("source_url"), "researchers": [], "syllabus": None})

meta = {"generated": datetime.date.today().isoformat(), "description": __doc__.strip().split("\n")[0],
        "researchers_source": "KAKEN 科学研究費助成事業データベース https://kaken.nii.ac.jp/"}
json.dump({"_meta": meta, "departments": out}, open(os.path.join(ROOT, "data/links/department-links.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "departments,", sum(1 for x in out if x["faculty_page"]), "with faculty page,",
      sum(1 for x in out if x["curriculum"]), "with curriculum,", sum(1 for x in out if x["researchers"]), "with KAKEN links")
