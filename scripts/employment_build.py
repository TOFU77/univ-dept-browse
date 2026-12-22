"""学部別の就職先業種分布をまとめる（新卒年収の代わり。2026-12-20 ユーザー指示）。

情報源
- 国立（東大・一橋）: 大学ポートレート（portraits.niad.ac.jp）の学部ページ「卒業・修了者の構成（産業別、男女別）」。
- 明治: 就職キャリア支援センター「業種別就職状況 学部別」PDF（日本標準産業分類）。
- 上智・中央・早稲田・青学・慶應・ICU・日本女子（学科別）: 大学公式の資料を data/employment/industries-official.csv に転記。
  中央は円グラフの割合（％）、早稲田は学部ごと上位5業種のみ。
業種の分け方は大学ごとに違うので、元の業種名（raw）を残したうえで、共通の13区分（category）にまとめる。

使い方: python3 scripts/employment_build.py [キャッシュdir]
出力: data/employment/by-faculty.json
"""
import csv
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/employment"
os.makedirs(CACHE, exist_ok=True)

PORTRAITS = {
    "ocha": {"文教育学部": "0204-1X05", "理学部": "0204-1E01", "生活科学部": "0204-1Q02"},
    "uec": {"情報理工学域": "0216-1Y20"},
    "utokyo": {"文学部": "0172-1A01", "法学部": "0172-1C05", "経済学部": "0172-1C09", "教育学部": "0172-1S01",
               "教養学部": "0172-1X01", "理学部": "0172-1E01", "工学部": "0172-1G01", "農学部": "0172-1K01",
               "薬学部": "0172-1M10", "医学部": "0172-1M04"},
    "hitotsubashi": {"商学部": "0220-1C28", "経済学部": "0220-1C09", "法学部": "0220-1C05", "社会学部": "0220-1C01",
                     "ソーシャル・データサイエンス学部": "0220-1Z71"},
}
MEIJI = "https://www.meiji.ac.jp/shushoku/6t5h7p00000c2zmv-att/qfki0t00000iz6yt.pdf"
MEIJI_COLS = ["法学部", "商学部", "政治経済学部", "文学部", "理工学部", "農学部", "経営学部",
              "情報コミュニケーション学部", "国際日本学部", "総合数理学部"]

# 共通の区分（表示順）と、元の業種名からの振り分け
CATS = ["メーカー", "情報通信", "金融・保険", "商社・小売", "専門サービス", "建設・不動産", "運輸・旅行",
        "インフラ", "マスコミ", "教育", "医療・福祉", "公務", "その他"]
RULES = [
    ("マスコミ", r"マスコミ|放送|新聞|出版|広告"),
    ("情報通信", r"情報|通信"),
    ("金融・保険", r"金融|保険"),
    ("公務", r"公務"),
    ("インフラ", r"電気・ガス|熱供給|水道"),
    ("建設・不動産", r"建設|不動産|物品賃貸|リース"),
    ("運輸・旅行", r"運輸|郵便|旅行"),
    ("商社・小売", r"卸|小売|商業"),
    ("専門サービス", r"専門|学術|調査|法務"),
    ("教育", r"教育|学習支援"),
    ("医療・福祉", r"医療|福祉"),
    ("メーカー", r"製造|メーカー|工業|機械器具|食料品|繊維|印刷|鉄鋼"),
]


UNKNOWN = {"上記以外", "業種不明"}


def cat(raw):
    # 元の区分は分割できないため、複数分野を含む武蔵美の項目は「その他」にまとめる。
    if raw in ("展示・装飾・ファッション・TV・映画", "出版・印刷・広告・デザイン事務所", "公務・教育系"):
        return "その他"
    if raw == "建築・インテリア・住宅":
        return "建設・不動産"
    if raw.endswith("製造業"):
        return "メーカー"
    for c, pat in RULES:
        if re.search(pat, raw):
            return c
    return "その他"


def fetch(url, name):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        with urllib.request.urlopen(url, timeout=60) as r:
            open(path, "wb").write(r.read())
    return path


def portraits(uid, fac, code):
    url = f"https://portraits.niad.ac.jp/faculty/graduation-employment/{code[:4]}/{code}-01-01.html"
    s = open(fetch(url, f"{code}.html"), encoding="utf-8").read()
    i = s.find("産業別、男女別")
    body = s[i:s.find("</table>", i)]
    items = {}
    for tr in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        ths = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", tr, re.S)]
        tds = [re.sub(r"\D", "", x) for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if not tds or not ths:
            continue
        n = sum(int(x) for x in tds if x)
        if n:
            raw = html.unescape(ths[-1])
            items[raw] = items.get(raw, 0) + n
    yr = re.search(r"\((\d{4})年5月1日現在\)", s)
    return {"url": url, "year": int(yr.group(1)) - 1 if yr else None, "items": items, "unit": "count",
            "note": "大学ポートレート（産業分類は学校基本調査）。年度は卒業年度。"}


def meiji():
    pdf = fetch(MEIJI, "meiji_gyoshu.pdf")
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    out = {f: {} for f in MEIJI_COLS}
    for line in t.splitlines():
        m = re.match(r"\s*(\S.*?)\s{2,}((?:\d[\d,]*\s+){10}\d[\d,]*)\s*$", line)
        if not m:
            continue
        name = m.group(1).strip()
        if name in ("卒業者数", "就職者数", "大学院進学（国外含む）", "各種学校入学（国外含む）", "各種試験受験"):
            continue
        nums = [int(x.replace(",", "")) for x in m.group(2).split()][:10]
        for f, n in zip(MEIJI_COLS, nums):
            if n:
                out[f][name] = n
    return out


def main():
    res = {}
    for uid, facs in PORTRAITS.items():
        for fac, code in facs.items():
            r = portraits(uid, fac, code)
            res.setdefault(uid, {})[fac] = r
    for fac, items in meiji().items():
        res.setdefault("meiji", {})[fac] = {"url": MEIJI, "year": None, "items": items, "unit": "count",
                                            "note": "明治大学 業種別就職状況（学部別）。日本標準産業分類。資料に年度の表記がない（2024年3月現在の版より新しい）。"}
    for r in csv.DictReader(open(os.path.join(ROOT, "data/employment/industries-official.csv"), encoding="utf-8")):
        e = res.setdefault(r["university"], {}).setdefault(r["faculty"], {
            "url": r["source_url"], "year": int(r["year"]) if r["year"] else None, "items": {},
            "unit": "count" if r["count"] else "share",
            "note": {"musabi": "全学の業種別就職状況。複数分野をまたぐ業種はその他に含む。卒業年度の明記なし。",
                     "tuat": "学部別進路状況。製造業の内訳を合算。",
                     "kaiyodai": "学部別就職者数の男女計。",
                     "tufs": "大学概要データの進路状況、学部別男女計。",
                     "sophia": "上智大学 卒業・修了者進路状況報告書（業種別進路状況）。",
                     "chuo": "中央大学 業種別就職状況（円グラフの割合を転記）。",
                     "waseda": "早稲田大学 学部別進路状況（各学部の上位5業種のみ）。",
                     "aoyama": "青山学院大学 就職決定者数【業種別】（学部）。日本標準産業分類の大分類に集計。",
                     "keio": "慶應義塾大学 業種別就職および進学等状況（塾生サイト、Googleドライブ配布）。",
                     "icu": "国際基督教大学 業種別就職状況（円グラフの割合を転記）。",
                     "jwu": "日本女子大学 業種別就職状況（学科別の帯グラフ。色の幅から割合を読み取った）。"}.get(r["university"]),
            # 学科単位の値は faculty 列を「学部|学科」にし、label に元の資料の学科名を書く
            "label": r.get("label") or None})
        e["items"][r["industry"]] = float(r["count"] or r["share_pct"])
    # 共通区分にまとめ、割合（％）を付ける
    for uid, facs in res.items():
        for fac, e in facs.items():
            # 「上記以外」「業種不明」は業種が分からないので割合の分母から外す
            known = {k: v for k, v in e["items"].items() if k not in UNKNOWN}
            e["unknown"] = sum(v for k, v in e["items"].items() if k in UNKNOWN)
            tot = sum(known.values())
            agg = {}
            for raw, n in known.items():
                agg[cat(raw)] = agg.get(cat(raw), 0) + n
            e["total"] = tot if e["unit"] == "count" else None
            e["top5_only"] = uid == "waseda"
            e["categories"] = [{"category": c, "share": round(100 * agg[c] / tot, 1)}
                               for c in sorted(agg, key=lambda c: -agg[c]) if tot]
    meta = {"retrieved": date.today().isoformat(), "categories": CATS,
            "note": "業種の区分は大学ごとに異なるため、元の業種名（items）と共通区分（categories）を両方持つ。"
                    "早稲田は上位5業種のみなので、割合は上位5業種の中での比率。「上記以外」「業種不明」は割合の分母から除き unknown に人数を残す。"}
    json.dump({"_meta": meta, "universities": res},
              open(os.path.join(ROOT, "data/employment/by-faculty.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for uid, facs in res.items():
        print(uid, len(facs), {f: e["categories"][:2] for f, e in list(facs.items())[:1]})


if __name__ == "__main__":
    main()
