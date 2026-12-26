"""配布用データ（JSON・CSV・manifest）、データ案内ページの中身、サイトマップを作る共通部品。

semi-innov-triangle（scripts/）、EPRVALCHNview（tools/）、semi-tech-dashboard-draft（pipeline/）に
同じ内容を置く。直すときは三つとも直す。標準ライブラリだけで動く。

表は {"name", "title", "about", "fields": [(列名, 説明)], "rows": [dict]} で渡す。
書き出すのは fields に挙げた列だけ。台帳に列が増えても、ここに挙げるまで公開されない。
"""
import csv
import hashlib
import html
import io
import json
from pathlib import Path

FORMAT_VERSION = "1.0"
AUTHOR = "福田徹"
LICENSE_NAME = "CC BY-NC 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-nc/4.0/deed.ja"
SITES = {   # 三つの配布元。データ案内ページから互いに行き来できるようにする
    "https://tofu77.github.io/semi-innov-triangle/": "技術創出事例分析",
    "https://tofu77.github.io/EPRVALCHNview/": "バリューチェーン・ブロックビューワー",
    "https://tofu77.github.io/semi-tech-dashboard-draft/": "技術開発マップ",
}
esc = html.escape


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = text.encode("utf-8")
    if not path.exists() or path.read_bytes() != raw:   # 変わらないファイルには触れない
        path.write_bytes(raw)
    return raw


def cell(v):
    """CSV の一欄。値なしは空欄、並びは ; でつなぐ。"""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        if any(";" in str(x) for x in v):
            raise ValueError(f"区切りの ; を含む値がある: {v}")
        return ";".join(map(str, v))
    return v


def export(out, info, tables):
    """docs/data/ に表ごとの JSON・CSV と manifest.json を書く。"""
    base, files = info["base"] + "data/", []
    for t in tables:
        cols = [f[0] for f in t["fields"]]
        rows = [{k: r[k] for k in cols} for r in t["rows"]]
        head = {"format_version": FORMAT_VERSION, "dataset": info["name"], "table": t["name"], "data_date": info["data_date"],
                "creator": AUTHOR, "license": LICENSE_URL, "license_scope": info["license_scope"], "documentation": base}
        # 一行に一件。差分が読みやすく、全体は一つの JSON になる
        lines = ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        text = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + f',\n "records": [\n{lines}\n]}}\n'
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        w.writerows([cell(r[k]) for k in cols] for r in rows)
        for ext, kind, body in (("json", "application/json", text), ("csv", "text/csv", "\ufeff" + buf.getvalue())):   # 表計算ソフト用に BOM を付ける
            raw = write(Path(out) / f'{t["name"]}.{ext}', body)
            files.append({"table": t["name"], "path": f'data/{t["name"]}.{ext}', "url": f'{base}{t["name"]}.{ext}', "media_type": kind,
                          "encoding": "UTF-8" if ext == "json" else "UTF-8 (BOM)", "records": len(rows), "bytes": len(raw),
                          "sha256": hashlib.sha256(raw).hexdigest(), "description": t["title"]})
    manifest = {"format_version": FORMAT_VERSION, "dataset": info["name"], "title": info["title"], "description": info["description"],
                "data_date": info["data_date"], "data_date_note": info["data_date_note"], "creator": AUTHOR,
                "homepage": info["base"], "documentation": base, "repository": info["repository"],
                "license": {"name": LICENSE_NAME, "url": LICENSE_URL, "applies_to": info["license_scope"], "does_not_apply_to": info["license_excluded"]},
                "stability": "公開時点の内容。更新、形式の維持、過去の版の保存は約束しない。",
                "counts": {t["name"]: len(t["rows"]) for t in tables}, "excluded": info["excluded"], "files": files}
    write(Path(out) / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")


def notice(info, level=2):
    """「事例とデータの利用について」。各アプリの見方とデータ案内ページに同じ文を載せる。"""
    return f'''<h{level}>事例とデータの利用について</h{level}>
<p>本サイトは、個人の調査・研究の成果を無償で公開しています。検索や機械的な情報収集を通じて、ここに収めた事例が見つかり、研究や学習に役立つことを歓迎します。</p>
<p>掲載内容には作者独自の分類、推定、評価が含まれます。正確性、完全性、最新性、特定の目的への適合性は保証していません。重要な判断に用いる際は、各事例の出典をご確認ください。</p>
<p>ファイルは公開時点の内容で配布しています。更新、仕様の維持、継続的な提供は保証しておらず、予告なく変更・中断・終了する場合があります。必要なデータはお手元に保存してご利用ください。</p>
<p>個別のお問い合わせ、技術サポート、機能追加のご要望には対応していません。</p>
<p>© 2026 {AUTHOR}<br>作者が対象と明示した文章・図表・データには <a href="{LICENSE_URL}" rel="license noopener">{LICENSE_NAME}</a> を適用します。利用時は作者名、出典、ライセンスを示し、変更した場合はその旨を明記してください。商用利用は許諾していません。第三者の著作物やプログラムはこの表示の対象外です。適用範囲は<a href="{info["repository"]}/blob/main/LICENSE" rel="noopener">LICENSE</a>に記しています。</p>'''


def size(n):
    return f"{n / 1024:,.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


def page_body(out, info, tables, extra=""):
    """データ案内ページの本文。export の後に呼ぶ（ファイルの大きさを読む）。"""
    def link(name, ext):
        return f'<a href="{name}.{ext}" download>{ext.upper()}</a>（{size((Path(out) / f"{name}.{ext}").stat().st_size)}）'
    downloads = "".join(f'<tr><th scope="row"><a href="#{t["name"]}">{esc(t["title"])}</a></th><td>{len(t["rows"]):,}</td><td>{link(t["name"], "json")}</td><td>{link(t["name"], "csv")}</td></tr>' for t in tables)
    fields = "".join(f'<h3 id="{t["name"]}">{esc(t["title"])}　<code>{t["name"]}</code></h3><p>{esc(t["about"])}</p><div class="table"><table><thead><tr><th scope="col">項目</th><th scope="col">内容</th></tr></thead><tbody>'
                     + "".join(f'<tr><th scope="row"><code>{k}</code></th><td>{esc(d)}</td></tr>' for k, d in t["fields"]) + "</tbody></table></div>" for t in tables)
    rows = lambda pairs: "".join(f"<li><strong>{esc(a)}</strong>　{esc(b)}</li>" for a, b in pairs)
    others = "".join(f'<li><a href="{u}data/">{esc(n)}のデータ</a></li>' for u, n in SITES.items() if u != info["base"])
    return f'''<h1>研究・分析用データ</h1>
<p>{esc(info["description"])}</p>
<p>データの基準日：{info["data_date"]}（{esc(info["data_date_note"])}）　形式の版：{FORMAT_VERSION}</p>
<h2>ダウンロード</h2>
<div class="table"><table><thead><tr><th scope="col">表</th><th scope="col">件数</th><th scope="col">JSON</th><th scope="col">CSV</th></tr></thead><tbody>{downloads}</tbody></table></div>
<p>件数、各ファイルのURL、利用条件は <a href="manifest.json">manifest.json</a> にまとめました。登録やAPIキーは要りません。一括で保存し、手元で検索・集計してください。</p>
<h2>取得例</h2>
<pre><code>{esc(info["example"].strip())}</code></pre>
<h2>値を読むときの注意</h2><ul>{rows(info["notes"])}</ul>
<h2>項目の定義</h2>
<p>JSON は <code>records</code> に一件ずつ並びます。値がない項目は JSON では null、CSV では空欄です。CSV では、複数の値を ; でつなぎます。CSV の文字コードは BOM 付きの UTF-8 です。</p>
{fields}
<h2>データに含めていないもの</h2><ul>{"".join(f"<li>{esc(x)}</li>" for x in info["excluded"])}</ul>
{extra}
<h2>関連するデータ</h2><p>{esc(info["cross"])}</p><ul>{others}</ul>
{notice(info)}'''


def jsonld(info, tables):
    """Schema.org の Dataset。画面に出している内容だけを使う。"""
    base = info["base"] + "data/"
    d = {"@context": "https://schema.org", "@type": "Dataset", "name": info["title"], "description": info["description"], "url": base,
         "inLanguage": "ja", "creator": {"@type": "Person", "name": AUTHOR}, "license": LICENSE_URL, "isAccessibleForFree": True, "version": FORMAT_VERSION,
         "distribution": [{"@type": "DataDownload", "name": f'{t["title"]}（{e.upper()}）', "encodingFormat": m, "contentUrl": f'{base}{t["name"]}.{e}'}
                          for t in tables for e, m in (("json", "application/json"), ("csv", "text/csv"))]}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def sitemap(path, urls):
    """更新日は確かな記録がないため書かない。"""
    write(path, '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{esc(u)}</loc></url>\n" for u in urls) + "</urlset>\n")


def inspect(docs, base):
    """生成物の検査。manifest と実ファイル、JSON と CSV、サイトマップの行き先、出してはいけない文字列を照合する。"""
    docs, err = Path(docs), []
    m = json.loads((docs / "data/manifest.json").read_text(encoding="utf-8"))
    listed = {f["path"] for f in m["files"]} | {"data/manifest.json", "data/index.html"}
    for p in (docs / "data").rglob("*"):
        if p.is_file() and p.relative_to(docs).as_posix() not in listed:
            err.append(f"manifest に無いファイル: {p.name}")
    tables = {}
    for f in m["files"]:
        raw = (docs / f["path"]).read_bytes().replace(b"\r\n", b"\n")   # Windows の改行変換を戻して照合する
        if f["url"] != base + f["path"]:
            err.append(f'{f["path"]}: URL が違う')
        if (len(raw), hashlib.sha256(raw).hexdigest()) != (f["bytes"], f["sha256"]):
            err.append(f'{f["path"]}: 大きさかハッシュが manifest と違う')
        text = raw.decode("utf-8-sig")
        if f["path"].endswith(".json"):
            rows = tables[f["table"]] = json.loads(text)["records"]
        else:
            rows = list(csv.DictReader(io.StringIO(text)))
            want = [{k: str(cell(v)) for k, v in r.items()} for r in tables[f["table"]]]
            if rows != want:
                err.append(f'{f["path"]}: JSON と内容が違う')
        if len(rows) != f["records"]:
            err.append(f'{f["path"]}: 件数が manifest と違う')
        for bad in ("drive.google.com", "docs.google.com", "mailto:", "localhost", "C:\\"):
            if bad in text:
                err.append(f'{f["path"]}: 公開できない文字列 {bad}')
    for u in (docs / "sitemap.xml").read_text(encoding="utf-8").split("<loc>")[1:]:
        u = html.unescape(u.split("</loc>")[0])
        p = docs / u.removeprefix(base)
        if not u.startswith(base) or not (p / "index.html" if u.endswith("/") else p).is_file():
            err.append(f"sitemap.xml: 行き先が無い {u}")
    return err, tables
