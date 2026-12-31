"""検索から来た高校生に向けた紹介ページ docs/guide/index.html を作る。

案内文はこのファイルに書く。学科数、分野の一覧、関心ごとの学科の例は、配布用データ docs/data/ から数えるので、先に open_data.py を実行する。
画面の写真 docs/guide/*.webp は手で撮ったもの。画面を大きく変えたら撮り直す。

使い方: python3 scripts/guide_page.py
"""
import json
from collections import Counter, defaultdict

from open_data import ROOT, SITE, STYLE
from open_data_core import esc

# 学部をまたいで学べる関心の例。文系・理系のどちらかに寄らないように選ぶ
TOPICS = ["防災", "デザイン思考", "環境と生物多様性", "美学美術史", "社会保障", "考古学", "ゲーム理論", "空間情報学（地図データとGIS）"]

CSS = """
.lead{font-size:1.02rem}.go{display:flex;flex-wrap:wrap;gap:10px;margin:1.4em 0}
.go a{flex:1 1 220px;padding:12px 16px;border:1px solid #d9cf91;border-radius:8px;color:#d9cf91;text-decoration:none;line-height:1.5}
.go a b{display:block;font-size:1.05rem}.go a.main{background:#d9cf91;color:#252945}
.topic{border-top:1px solid #3b3f5e;padding:14px 0 6px}.topic h3{margin:0;font-size:1.08rem}.topic p{margin:.3em 0}
.topic ul{list-style:none;padding:0;margin:.5em 0}.topic li{display:flex;flex-wrap:wrap;gap:0 12px;margin:0;padding:4px 0}
.topic li span{flex:0 0 12em;color:#a3abbb}.topic li a{flex:1 1 14em;padding:2px 0}
.topic summary{cursor:pointer;padding:8px 0;color:#d9cf91;font-size:.9rem}
.ways{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:24px}.ways h3{margin:.6em 0 .2em}.ways p{margin:.3em 0}
.ways img{width:100%;height:auto;display:block;border-radius:8px;border:1px solid #515369}
.fields{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:8px}.fields li{margin:0}
.fields a{display:block;padding:7px 12px;border:1px solid #515369;border-radius:6px;text-decoration:none}
.topic h3 small{margin-left:.8em;color:#a3abbb;font-weight:400}
.depts{list-style:none;padding:0;margin:.2em 0 1em}.depts li{padding:6px 0}.depts a{display:inline-block;padding:2px 0}.depts small{display:block;color:#a3abbb;font-size:.85rem;line-height:1.6}
.note{color:#a3abbb;font-size:.88rem}"""


def load(name):
    return json.loads((ROOT / f"docs/data/{name}.json").read_text(encoding="utf-8"))["records"]


def dept_name(d, university=True):
    """学科を置かない学部は学部名だけにする。"""
    head = d["university_name"] + " " if university else ""
    name = d["department"]
    return head + (d["faculty"] if "学科区分なし" in name else f'{d["faculty"]} {name}')


def dept_link(d, text, depth=1):
    return f'<a href="{esc(d["app_url"].replace(SITE, "../" * depth))}">{esc(text)}</a>'


def shell(title, desc, path, body, script):
    """紹介ページと分野ページに共通の外枠。path は docs/ からの場所。"""
    up, url = "../" * path.count("/"), SITE + path
    return f'''<!doctype html>
<!-- {script} が作る。直接編集しない -->
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#252945">
<link rel="icon" type="image/png" sizes="32x32" href="{up}assets/mascot/mascot-32.png">
<link rel="apple-touch-icon" href="{up}assets/mascot/mascot-180.png">
<title>{esc(title)}</title><link rel="canonical" href="{url}"><meta name="description" content="{esc(desc)}">
<meta property="og:type" content="website"><meta property="og:locale" content="ja_JP"><meta property="og:site_name" content="学部カタログ">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}assets/mascot/mascot-256.png"><meta name="twitter:card" content="summary">
<style>{STYLE}{CSS}</style></head>
<body><header><a class="brand" href="{up}"><img src="{up}assets/mascot/mascot-64.png" alt="" width="32" height="32">学部カタログ</a><a class="back" href="{up}">カタログを開く</a></header>
<main>
{body}
<p class="note">© 2026 福田徹　画像（アイコン・マスコットなど）の生成に ChatGPT を利用しています。　<a href="{up}data/">研究・分析用データ</a></p>
</main>
</body></html>
'''


def main():
    depts = {d["department_id"]: d for d in load("departments")}
    groups = load("groups")
    gname = {g["group_id"]: g["name"] for g in groups}
    concepts, teach = defaultdict(set), defaultdict(dict)
    for r in load("relations"):
        if r["relation"] == "topic_contains_concept":
            concepts[r["from_id"]].add(r["to_id"])
        elif r["relation"] == "department_teaches_concept":
            teach[r["to_id"]][r["from_id"]] = r["basis"]
    label = {t["label"]: t for t in load("topics")}

    used, topics = Counter(), ""      # 例に出す大学が偏らないように、まだ出していない大学から選ぶ
    for name in TOPICS:
        t, found = label[name], defaultdict(dict)
        for c in concepts[t["topic_id"]]:
            for d, basis in teach[c].items():
                g = depts[d]["group_id"]
                found[g][d] = min(found[g].get(d, True), basis != "required")
        rows = ""
        for g in sorted(found, key=lambda g: (-len(found[g]), g)):
            ok = [d for d in found[g] if "仮称" not in d] or list(found[g])
            pick = depts[min(ok, key=lambda d: (used[depts[d]["university_name"]], found[g][d], d))]
            used[pick["university_name"]] += 1
            rows += f'<li><span>{esc(gname[g])}</span>{dept_link(pick, dept_name(pick))}</li>'
        topics += (f'<section class="topic"><h3>{esc(name)}</h3><p>{esc(t["explanation"])}</p>'
                   f'<details{"" if topics else " open"}><summary>{len(found)}分野の{sum(map(len, found.values()))}学科で学べる。分野ごとの例</summary><ul>{rows}</ul></details></section>')

    size = Counter(d["group_id"] for d in depts.values())
    fields = ""
    for major in dict.fromkeys(g["major"] for g in groups):
        items = "".join(f'<li><a href="../fields/{g["group_id"].split(":")[1]}/">{esc(g["name"])} {size[g["group_id"]]}</a></li>'
                        for g in groups if g["major"] == major)
        fields += f'<h3>{esc(major)}</h3><ul class="fields">{items}</ul>'
    univs = defaultdict(list)
    for u, kind in dict.fromkeys((d["university_name"], d["university_type"]) for d in depts.values()):
        univs[kind].append(u)
    ulist = "".join(f"<li><strong>{esc(k)}</strong>　{esc('、'.join(v))}</li>" for k, v in univs.items())
    nu, nd, ng = sum(map(len, univs.values())), len(depts), len(groups)

    title = f"興味から大学の学部・学科を探す｜関東{nu}大学の学部カタログ"
    desc = f"学部が決められない高校生へ。気になることを出発点に、関東{nu}大学{nd}学科で学ぶ内容を、文系・理系や学部の枠を越えて見比べられる無料サイトの紹介と巡り方です。"
    body = f'''<h1>興味から、大学の学部・学科を探す</h1>
<p class="lead">学部がまだ決められない。気になることはあるけれど、どの学部で学べるのか分からない。そんな高校生のためのサイトです。関東の{nu}大学{nd}学科について、授業で何を学ぶのかを、学部や大学の枠を越えて見比べられます。無料で、登録は要りません。</p>
<div class="go"><a class="main" href="../explore/"><b>関心占いから始める</b>まだ決まっていない人へ</a><a href="../"><b>カタログを開く</b>気になる分野や大学がある人へ</a></div>

<h2>ひとつの興味は、いくつもの学部につながっている</h2>
<p>学部の名前だけで探すと、自分の興味に合う学科を見落とすことがあります。たとえば防災は、建物や地盤の側からも、地理や政策の側からも学べます。各大学が公開しているカリキュラムをもとに、分野をまたいで学べるテーマの例を挙げました。件数の行を押すと例が開き、学科名を押すと、その学科で学ぶ内容が開きます。</p>
{topics}
<p class="note">数は、このサイトに載せたカリキュラムの項目から数えたものです。ここに出ていない学科でも、関連する授業があるかもしれません。</p>

<h2>3つの見方</h2>
<div class="ways">
<div><a href="../explore/"><img src="explore.webp" alt="関心占いの最初の画面" width="780" height="1040" loading="lazy"></a><h3><a href="../explore/">関心占い「よりみち学部帖」</a></h3><p>12の質問に答えると、学びのカードが届きます。気になったカードから、それを学べる学科へ進めます。向き不向きを判定するものではなく、知らなかった学びに出会うための占いです。</p></div>
<div><a href="../"><img src="catalog.webp" alt="カタログで学科の特色を見ている画面" width="780" height="1040" loading="lazy"></a><h3><a href="../">学部カタログ</a></h3><p>似た学科を、大学を横断して並べます。学科ごとの特色のほか、入試科目、偏差値、男女比、進学率、就職先の業種も見比べられます。</p></div>
<div><a href="../walk/"><img src="walk.webp" alt="散策モードで学科の街を歩いている画面" width="780" height="1040" loading="lazy"></a><h3><a href="../walk/">散策モード</a></h3><p>学科がお店になった街を歩きます。目当ての店へ向かう途中で、隣の分野の看板も目に入ります。</p></div>
</div>

<h2>迷い方に合わせた巡り方</h2>
<h3>何に興味があるのか、まだ分からない</h3>
<ol><li><a href="../explore/">関心占い</a>の質問に答えて、届いたカードをめくります。</li><li>気になったカードから学科を開き、どんなことを学ぶのかを読みます。</li><li>気になった学科は、カタログの☆で栞をはさんでおきます。</li></ol>
<h3>好きなことはあるが、どの学部か分からない</h3>
<ol><li>上のテーマの例か、下の分野の一覧から、近いものを開きます。</li><li>「特色」のラベルを押すと、やさしい解説が出ます。</li><li>「体系樹」で細かい区分を選ぶと、同じテーマを学ぶ別の分野の学科が見つかります。</li></ol>
<h3>志望する学部や大学が、だいたい決まっている</h3>
<ol><li><a href="../">カタログ</a>の「分野で見る」で、同じ分野の学科を大学どうしで見比べます。</li><li>「大学で見る」に切り替えて、その大学の隣の学部ものぞいてみます。</li><li>候補が絞れたら、大学の公式サイトで最新のカリキュラムと入試要項を確かめます。</li></ol>

<h2>{ng}の分野から探す</h2>
<p>数字は、載っている学科の数です。押すと、その分野で学ぶ内容と、大学ごとの学科の一覧が開きます。</p>
{fields}

<h2>載っている大学（{nu}校）</h2>
<ul>{ulist}</ul>

<h2>このサイトについて</h2>
<p>個人が作っている、大学から独立したサイトです。学ぶ内容は、各大学が公式に公開しているカリキュラムをもとにまとめました。偏差値と入試科目は、河合塾の Kei-Net の情報です。制度やカリキュラムは変わることがあるので、出願の前には必ず大学の公式サイトで確かめてください。</p>'''
    out = ROOT / "docs/guide/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(shell(title, desc, "guide/", body, "scripts/guide_page.py"), encoding="utf-8", newline="\n")
    print("docs/guide/", nu, "大学", nd, "学科", ng, "分野", len(desc), "字の説明文")


if __name__ == "__main__":
    main()
