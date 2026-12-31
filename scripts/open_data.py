"""研究・分析用データ（docs/data/）とデータ案内ページ、サイトマップ。publish_data.sh から呼ぶ。

EPRVALCHNview の tools/open_data.py と同じ作り。公開する列は tables() に挙げた分だけ。
画面が読むデータ（docs/app-data/）とは別に書き出す。Kei-Net など第三者のデータは入れない。
使い方: python3 scripts/open_data.py
"""
import csv
import json
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import quote

from open_data_core import esc, export, jsonld, page_body, sitemap

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://tofu77.github.io/univ-dept-browse/"
REPOSITORY = "https://github.com/TOFU77/univ-dept-browse"
SOURCES = ["data/curriculum/*.json", "data/curriculum/*.csv", ":!data/curriculum/*features.json", ":!data/curriculum/group-common.json",
           "data/taxonomy/concept-kaken-overrides.csv", "data/taxonomy/qualifications.json", "data/taxonomy/kakenhi_full_tree.json",
           "data/research/kaken-to-groups.json", "data/groups.json", "data/department-groups.json",
           "data/universities.json", "docs/explore/curriculum-topics.json"]
TYPES = {"private": "私立", "national": "国立", "public": "公立"}
RELATIONS = {
    "department_in_group": "学科 → 分野。学科をどの分野に置いたか",
    "department_teaches_concept": "学科 → 概念。学科のカリキュラムに出てくる概念",
    "concept_in_kaken": "概念 → 科研費の小区分。概念の中身が近い小区分",
    "concept_builds_strength": "概念 → 強み。その概念を学ぶときに生きる強み",
    "group_in_kaken": "分野 → 科研費の中区分。分野が近い中区分",
    "qualification_in_kaken": "国家資格 → 科研費の小区分。試験科目や養成課程の中心科目を扱う小区分",
    "topic_contains_concept": "学びのテーマ → 概念。分野が違っても同じ内容の概念を束ねたもの",
}
BASIS = {
    "required": "公式資料で必修と確かめた科目から取り出した",
    "elective_core": "公式資料の選択必修や学科基幹の科目群から取り出した",
    "area": "公式資料の専門科目群・専門領域・授業例から取り出した",
    "author": "公式資料の記載ではなく、作者の判断で対応させた",
}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def https(url):
    return url if (url or "").startswith("https://") else None


def curriculum():
    """分野ごとのファイルから (分野, 学科の行) を順に返す。"""
    for g in load("data/groups.json")["groups"]:
        path = ROOT / "data/curriculum" / f'{g["id"]}.json'
        if path.exists():
            for d in json.loads(path.read_text(encoding="utf-8"))["departments"]:
                yield g["id"], d


def tables():
    unis = {u["id"]: u for u in load("data/universities.json")["universities"]}
    basic = {(d["university"], d["faculty"], d["department"]): d["basic"] for d in load("data/export/catalog.json")["departments"]}
    kaken = [n for n in load("data/taxonomy/kakenhi_full_tree.json")["nodes"].values() if n["level"]]
    with open(ROOT / "data/curriculum/concept-glossary.csv", encoding="utf-8-sig") as f:
        glossary = list(csv.DictReader(f))
    strengths = {x["id"]: x["label"] for x in load("data/curriculum/strengths.json")["labels"]}
    quals = load("data/taxonomy/qualifications.json")
    spec = load("docs/explore/curriculum-topics.json")
    kid = {n["id"]: "kaken:" + n["code"] for n in kaken}

    rel = []

    def link(kind, a, b, basis="author", url=None):
        rel.append({"relation": kind, "from_id": a, "to_id": b, "basis": basis, "source_url": https(url)})

    departments = []
    for g, d in curriculum():
        key = (d["university"], d["faculty"], d["department"])
        i, u, b = "department:" + "|".join(key), unis[d["university"]], basic[key]
        departments.append({"department_id": i, "university_name": u["name"], "university_type": TYPES[u["type"]], "faculty": d["faculty"], "department": d["department"],
                            "unit_note": (b.get("unit_note") or "").split(" 入試と")[0] or None, "group_id": "group:" + g, "curriculum_year": d.get("year"), "source_url": https(d["source_url"]),
                            "faculty_url": https(b.get("faculty_url")), "app_url": SITE + "?dept=" + quote("|".join(key))})
        link("department_in_group", i, "group:" + g)
        done = set()   # 同じ概念が複数の欄にあるときは、根拠の強いほうを採る
        for col, basis in (("tags", "required"), ("core_tags", "elective_core"), ("weak_tags", "area")):
            for c in d.get(col) or []:
                if c not in done:
                    done.add(c)
                    url = d.get("core_source_url") if col == "core_tags" else None
                    link("department_teaches_concept", i, f"concept:{g}/{c}", basis, url or d["source_url"])

    concepts = []
    for r in glossary:
        i = f'concept:{r["group_id"]}/{r["concept"]}'
        concepts.append({"concept_id": i, "group_id": "group:" + r["group_id"], "label": r["label"], "explanation": r["explanation"], "social": r["social"] or None})
        for s in filter(None, r["strengths"].split(";")):
            link("concept_builds_strength", i, "strength:" + s)
    for k, ls in load("data/taxonomy/concept-kaken.json")["links"].items():
        for l in ls:
            link("concept_in_kaken", "concept:" + k, "kaken:" + (l.get("code") or l["mid"]))

    groups = load("data/groups.json")["groups"]
    names = {g["id"] for g in groups if g.get("kind") != "subfield"}
    for m, v in load("data/research/kaken-to-groups.json")["map"].items():
        if "M_" + m not in kid:   # KAKEN の集計だけで使う符号（80 など）は審査区分表にない
            continue
        for g in v.get("groups") or []:
            link("group_in_kaken", "group:" + g, "kaken:" + m)

    for q in quals["items"]:
        for c in q["codes"]:
            link("qualification_in_kaken", "qualification:" + q["name"], "kaken:" + c)

    for t in spec["topics"]:
        for m in t["members"]:
            link("topic_contains_concept", t["id"].replace("topic/", "topic:"), "concept:" + m)

    vocabulary = [("strength", "strength:" + k, v, None) for k, v in strengths.items()] \
        + [("relation", k, v.split("。")[0], v.split("。", 1)[1]) for k, v in RELATIONS.items()] \
        + [("basis", k, k, v) for k, v in BASIS.items()] + [("route", k, v, None) for k, v in quals["routes"].items()]
    text = "。".join(f"{k}＝{v}" for k, v in BASIS.items())
    return [
        {"name": "departments", "title": "学科", "about": "一件が、一つの大学の一つの学科。学科のない学部は学部、ICUはメジャー、電気通信大学はプログラムを一件とする。",
         "fields": [("department_id", "学科の番号（department:大学|学部|学科）"), ("university_name", "大学名"), ("university_type", "国立・私立の別"), ("faculty", "学部名"),
                    ("department", "学科名"), ("unit_note", "学科以外の単位を一件としたときの説明"), ("group_id", "分野の番号（groups）"), ("curriculum_year", "カリキュラム資料の年度"),
                    ("source_url", "概念を取り出した公式資料のURL。値なしは、URLで示せる公開資料がないもの"), ("faculty_url", "学部の公式ページ"), ("app_url", "画面でこの学科を開くURL")],
         "rows": departments},
        {"name": "groups", "title": "分野", "about": "一件が、似た学科をまとめた一つの分野。",
         "fields": [("group_id", "分野の番号"), ("name", "分野の名前"), ("major", "大きな分類（学校基本調査の学科系統分類に準じる）")],
         "rows": [{"group_id": "group:" + g["id"], "name": g["name"], "major": g["major"]} for g in groups if g["id"] in names]},
        {"name": "concepts", "title": "カリキュラムの概念", "about": "一件が、ある分野で学ぶ一つの概念。同じ内容でも分野ごとに一件とし、分野をまたぐ同じ内容は topics で束ねる。",
         "fields": [("concept_id", "概念の番号（concept:分野/概念）"), ("group_id", "分野の番号（groups）"), ("label", "名前"), ("explanation", "高校生向けの解説"), ("social", "社会でどう役立つか")],
         "rows": concepts},
        {"name": "topics", "title": "学びのテーマ", "about": "一件が、分野をまたいで同じ内容の概念を束ねた一つのテーマ。束ねる相手のない概念は載せていない。",
         "fields": [("topic_id", "テーマの番号"), ("label", "名前"), ("explanation", "問いかけの形にした紹介")],
         "rows": [{"topic_id": t["id"].replace("topic/", "topic:"), "label": t["label"], "explanation": t.get("explanation")} for t in spec["topics"]]},
        {"name": "qualifications", "title": "国家資格", "about": "一件が、一つの国家資格。高校生が名前から仕事を思い浮かべられるものに絞った。",
         "fields": [("qualification_id", "資格の番号（qualification:名前）"), ("name", "名前"), ("work", "仕事の中身"), ("route", "取り方の種類（vocabulary の route）"), ("how", "取り方"),
                    ("source_url", "取り方を確かめた公式の案内"), ("retrieved", "確かめた日")],
         "rows": [q | {"qualification_id": "qualification:" + q["name"]} for q in quals["items"]]},
        {"name": "kaken_categories", "title": "科研費の審査区分", "about": "一件が、科研費の大区分・中区分・小区分の一つ。番号と名称は日本学術振興会の審査区分表による（このデータの利用許諾の対象外）。",
         "fields": [("kaken_id", "区分の番号（kaken:符号）"), ("code", "審査区分表の符号"), ("level", "large＝大区分、medium＝中区分、small＝小区分"), ("name", "名称"),
                    ("parent_ids", "一つ上の区分。小区分は複数の中区分に属することがある")],
         "rows": [{"kaken_id": kid[n["id"]], "code": n["code"], "level": ("large", "medium", "small")[n["level"] - 1], "name": n["name"],
                   "parent_ids": [kid[p] for p in n["parent_ids"] if p in kid]} for n in kaken]},
        {"name": "relations", "title": "関連性", "about": "一件が、ある項目から別の項目への一つのつながり。どの表の項目かは、番号の「:」より前で分かる。",
         "fields": [("relation", "つながりの種類（vocabulary の relation）"), ("from_id", "つなぐ元の番号"), ("to_id", "つなぐ先の番号"), ("basis", "根拠。" + text),
                    ("source_url", "根拠にした公式資料のURL")],
         "rows": rel},
        {"name": "vocabulary", "title": "符号の一覧", "about": "ほかの表で使う符号の名前。強み（strength）もここに載せる。",
         "fields": [("code_type", "符号の種類"), ("id", "符号"), ("name", "名前"), ("description", "説明")],
         "rows": [dict(zip(("code_type", "id", "name", "description"), v)) for v in vocabulary]},
    ]


def data_date():
    """元データを最後に変えた日。未コミットの変更があれば今日、なければ Git の記録の日付。"""
    git = lambda *a: subprocess.run(["git", *a, "--", *SOURCES], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return date.today().isoformat() if git("status", "--porcelain") else git("log", "-1", "--format=%cs")


def info(T):
    n = {t["name"]: t["rows"] for t in T}
    count = lambda k, **w: sum(all(r[a] == b for a, b in w.items()) for r in n[k])
    teach = count("relations", relation="department_teaches_concept")
    unis = len({d["university_name"] for d in n["departments"]})
    return {
        "base": SITE, "name": "univ-dept-browse", "title": "大学の学科・カリキュラムの概念・学問分類の関連性データ", "repository": REPOSITORY,
        "description": f'関東の{unis}大学{len(n["departments"])}学科について、公式のカリキュラム資料から取り出した概念{len(n["concepts"])}件と、'
                       f'科研費の審査区分、国家資格{len(n["qualifications"])}件とのつながりをまとめたデータです。',
        "data_date": data_date(), "data_date_note": "学科・概念・対応づけの元データを最後に改めた日",
        "license_scope": "作者による分野の分け方、概念の整理と解説、テーマの束ね方、項目どうしの対応づけ",
        "license_excluded": "大学・学部・学科の名称と大学の公式資料、科研費の審査区分の番号と名称、国家資格の名称と公式の案内、画像、プログラム",
        "excluded": ["偏差値、入試の方式と科目、学生数、進学率（Kei-Net などの第三者のデータのため）", "就職先の業種（各大学の公表資料のデータのため）",
                     "科研費の採択件数や大学の順位（KAKEN と日本学術振興会のデータのため）", "資料から書き出した科目名（source_url の公式資料で確かめられます）",
                     "カリキュラムを読み取ったときの作業メモ", "画面が計算する「特色」「共通の土台」の区分（relations から数え直せます）", "関心占いの質問と推薦の計算", "アイコンなどの画像"],
        "notes": [("作り方", "概念の取り出し、解説、対応づけは、公式資料をもとに生成AI（Claude）を使って作成しました。専門家の査読は受けていません。"),
                  ("学科と概念の根拠", f'{teach:,}件のうち、必修で確かめた required は{count("relations", relation="department_teaches_concept", basis="required"):,}件です。ほかは basis で区別しています。'),
                  ("ないことの意味", "学科と概念のつながりがないことは、その内容を学べないことを意味しません。公開資料の詳しさは大学によって違います。"),
                  ("学び方の形式", "ゼミや卒業研究など、学び方の形式にあたる概念は、科研費の小区分につないでいません。"),
                  ("国家資格", "小区分とのつながりは、学問の内容の近さです。学科を卒業して受験資格が得られるかどうかは示していません。"),
                  ("科研費の審査区分", "番号と名称の出典は、日本学術振興会の「審査区分表」（https://www.jsps.go.jp/j-grantsinaid/02_koubo/shinsakubun.html）です。"),
                  ("対象の偏り", "大学は高校生の進路選びのために選んだもので、無作為に選んだ標本ではありません。")],
        "example": f'''
# 「プログラミング」を学ぶ学科を、分野をまたいで取り出す（Python、標準ライブラリだけ）
import json, urllib.request
def load(name):
    return json.load(urllib.request.urlopen(f"{SITE}data/{{name}}.json"))["records"]
rel = load("relations")
concepts = {{r["to_id"] for r in rel if r["from_id"] == "topic:programming"}}
for r in rel:
    if r["relation"] == "department_teaches_concept" and r["to_id"] in concepts:
        print(r["from_id"], r["basis"])

# 保存する
curl -O {SITE}data/relations.csv''',
    }


STYLE = """:root{color-scheme:dark;background:#1f2233;color:#e4e3d8;font-family:"Yu Gothic UI","Yu Gothic","游ゴシック","Hiragino Sans","Noto Sans JP","Meiryo",sans-serif}
*{box-sizing:border-box}body{margin:0;overflow-wrap:anywhere}a{color:#79bee0;text-underline-offset:.2em}a:focus-visible{outline:2px solid #a7d950;outline-offset:3px}
header{max-width:960px;margin:auto;padding:14px clamp(16px,4vw,40px);display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:.88rem}
header .brand{display:flex;align-items:center;gap:8px;color:#d9d9cc;text-decoration:none}header .back{border:1px solid #515369;border-radius:5px;padding:9px 12px;text-decoration:none}
main{max-width:960px;margin:0 auto 32px;padding:clamp(20px,4vw,44px) clamp(16px,4vw,40px);background:#2b2f48;border-top:2px solid #7d309c;font-size:.94rem;line-height:1.85}
h1{font-size:clamp(1.4rem,5vw,1.9rem);line-height:1.5;margin:0 0 .6em}h2{font-size:1.18rem;margin:2.2em 0 .6em;color:#d9cf91}h3{font-size:1rem;margin:1.8em 0 .4em}
.table,pre{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.85rem}th,td{border-bottom:1px solid #3b3f5e;padding:7px 12px 7px 0;text-align:left;vertical-align:top}
tbody th{font-weight:400;white-space:nowrap}thead th{white-space:nowrap}pre{background:#1f2233;padding:12px 16px;border-radius:6px;font-size:.8rem;line-height:1.6;overflow-wrap:normal}
code{font-family:Consolas,"SFMono-Regular",Menlo,monospace}li{margin:.4em 0}"""


def page(out, I, T):
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#252945">
<link rel="icon" type="image/png" sizes="32x32" href="../assets/mascot/mascot-32.png">
<link rel="apple-touch-icon" href="../assets/mascot/mascot-180.png">
<title>研究・分析用データ — 学部カタログ</title><link rel="canonical" href="{SITE}data/"><meta name="description" content="{esc(I["description"])}">
{jsonld(I, T)}
<style>{STYLE}</style></head>
<body><header><a class="brand" href="../"><img src="../assets/mascot/mascot-64.png" alt="" width="32" height="32">学部カタログ</a><a class="back" href="../">カタログに戻る</a></header>
<main>{page_body(out, I, T)}</main>
</body></html>
'''


def main():
    T = tables()
    I = info(T)
    out = ROOT / "docs/data"
    export(out, I, T)
    (out / "index.html").write_text(page(out, I, T), encoding="utf-8", newline="\n")
    sitemap(ROOT / "docs/sitemap.xml", [SITE, SITE + "guide/", SITE + "explore/", SITE + "walk/", SITE + "data/"]
            + [f'{SITE}fields/{g["group_id"].split(":")[1]}/' for t in T if t["name"] == "groups" for g in t["rows"]])
    print("docs/data/", {t["name"]: len(t["rows"]) for t in T})


if __name__ == "__main__":
    main()
