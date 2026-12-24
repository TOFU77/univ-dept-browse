"""河合塾Kei-Net大学検索システムから、対象校の学部・学科別データを集める。

集めるもの（すべて Kei-Net の各大学ページ。学生数・進路は Kei-Net が大学ポートレート／大学基本情報から作成したもの）
- border   : 偏差値（ボーダーライン）の「学部学科ランク」（全統模試の偏差値、2.5刻み）
- students : 学部別の学生数と男女の内訳（大学によって男女が空欄）
- progress : 学部（一部学科）別の卒業者・進学者・就職者（学士課程）
- selection: 総合型選抜（exam_ao）・学校推薦型選抜の公募制（exam_rec）の実施学部・学科と方式名
             ※ Kei-Net に載るのは公募制のみ。指定校推薦は含まない。

使い方:
  python3 scripts/keinet_fetch.py                  全大学を取り直す
  python3 scripts/keinet_fetch.py kaiyodai tuat    指定した大学だけ取り直し、ほかの大学の値は残す
  python3 scripts/keinet_fetch.py --find 海洋 14   大学名の一部と都道府県番号（省略時は13=東京）から大学コードを調べる
取得したHTMLは KEINET_CACHE（既定 /tmp/keinet）に残る。最新を取り直すときは空にする。
出力: data/admissions/keinet.json
"""
import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("KEINET_CACHE", "/tmp/keinet")
BASE = "https://search.keinet.ne.jp"
# Kei-Net の大学コードは data/universities.json の keinet_code
UNIS = json.load(open(os.path.join(ROOT, "data/universities.json"), encoding="utf-8"))["universities"]
CODES = {u["id"]: u["keinet_code"] for u in UNIS if u.get("keinet_code")}
PAGES = {
    "border": "general/border_rate",
    "students": "outline/department",
    "progress": "outline/admission_employment",
    "ao": "recommend/exam_ao",
    "rec": "recommend/exam_rec",
}


def get(code, page):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{code}_{page.replace('/', '_')}.html")
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        url = f"{BASE}/{code}/{page}"
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
        except Exception as e:  # 404（その方式なし）など
            print("skip", url, e, file=sys.stderr)
            data = b""
        open(path, "wb").write(data)
        time.sleep(1)
    s = open(path, encoding="utf-8", errors="ignore").read()
    if "<title>404" in s:
        return ""
    return s


def text(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def num(s):
    s = s.replace(",", "").strip()
    return float(s) if re.fullmatch(r"[\d.]+", s) else None


def parse_border(s):
    """学部学科ランク（2つ目のタブ）: {faculty: {"faculty": 値, "departments": {学科: 値}}}"""
    parts = s.split('class="tabcontent')
    if len(parts) < 3:
        return {}
    t = parts[2]
    out = {}
    for m in re.finditer(r'<dt class="trigger[^"]*">(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', t, re.S):
        head, body = m.group(1), m.group(2)
        fac = text(re.search(r'<p class="kn-txt">(.*?)</p>', head, re.S).group(1))
        v = re.search(r"偏差値</span>\s*<span>([^<]*)</span>", head)
        rows = {}
        for r in re.finditer(r'<td class="_ta-l">(.*?)</td>\s*<td class="_ta-c">(.*?)</td>', body, re.S):
            rows[text(r.group(1))] = num(text(r.group(2)))
        out[fac] = {"faculty": num(v.group(1)) if v else None, "departments": rows}
    return out


def parse_border_by_method(s):
    """方式別ランク（1つ目のタブ）の学部（東大は科類）ごとの偏差値の幅: {faculty: {"min", "max"}}"""
    parts = s.split('class="tabcontent')
    if len(parts) < 2:
        return {}
    out = {}
    for m in re.finditer(r'<dt[^>]*class="trigger[^"]*">(.*?)</dt>', parts[1], re.S):
        head = m.group(1)
        fac = re.search(r'<p class="kn-txt">(.*?)</p>', head, re.S)
        if not fac:
            continue
        v = re.search(r"偏差値</span>\s*<span[^>]*>([^<]*)</span>", head)
        if not v:
            continue
        nums = [float(x) for x in re.findall(r"\d+\.\d", v.group(1))]
        out[text(fac.group(1))] = {"min": min(nums), "max": max(nums)}
    return out


def parse_students(s):
    out = {}
    i = s.find("学生数<br>（男／女）")
    if i < 0:
        return out, None
    yr = re.search(r"※(\d{4})年度現在", s[i - 600:i])
    body = s[i:s.find("</table>", i)]
    for r in re.finditer(r"<tr>\s*<td>(.*?)</td>\s*<td[^>]*>(.*?)<td>", body, re.S):
        fac = text(r.group(1))
        cell = text(r.group(2))
        m = re.match(r"([\d,]+)(?:\s*（([\d,]+)／([\d,]+)）)?", cell)
        if not m:
            continue
        total = num(m.group(1))
        male = num(m.group(2)) if m.group(2) else None
        female = num(m.group(3)) if m.group(3) else None
        out[fac] = {"total": total, "male": male, "female": female}
    return out, (int(yr.group(1)) if yr else None)


def parse_progress(s):
    """学士課程の表だけ。{faculty: [{"department": 学科 or None, graduates, further_study, employed, other}]}"""
    i = s.find("学士課程")
    j = s.find("修士課程", i)
    yr = re.search(r"※(\d{4})年度卒業者", s[i:i + 400])
    body = s[i:j if j > 0 else None]
    out = {}
    for m in re.finditer(r'<dt class="trigger">(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', body, re.S):
        fac = text(m.group(1))
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", m.group(2), re.S):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if len(tds) < 5:
                continue
            dep = text(tds[0]) or None
            emp = re.match(r"[\d,]+", text(tds[3]))
            rows.append({
                "department": dep,
                "graduates": num(text(tds[1])),
                "further_study": num(text(tds[2])),
                "employed": num(emp.group(0)) if emp else None,
                "other": num(text(tds[4])),
            })
        out[fac] = rows
    return out, (int(yr.group(1)) if yr else None)


def parse_selection(s):
    """[{"faculty", "department", "program"}]"""
    out = []
    fac = dep = None
    for m in re.finditer(r'<dt class="(trigger dep_area[^"]*|trigger sub_area[^"]*|title)"[^>]*>(.*?)</dt>', s, re.S):
        kind, val = m.group(1), text(m.group(2))
        if kind.startswith("trigger dep_area"):
            fac, dep = val, None
        elif kind.startswith("trigger sub_area"):
            dep = val
        elif val and fac:
            out.append({"faculty": fac, "department": dep, "program": val})
    return out


def targets(args):
    """引数の大学ID（なければ全大学）。未登録のIDは止める。"""
    bad = [a for a in args if a not in CODES]
    if bad:
        sys.exit(f"data/universities.json に keinet_code がない: {', '.join(bad)}")
    return args or list(CODES)


def keep_others(path, ids):
    """一部の大学だけ取り直すとき、ほかの大学の既存の値と全体の取得日を引き継ぐ。"""
    if set(ids) == set(CODES) or not os.path.exists(path):
        return {"_meta": {"retrieved": date.today().isoformat()}, "universities": {}}
    return json.load(open(path, encoding="utf-8"))


def find(name, pref="13"):
    s = urllib.request.urlopen(f"{BASE}/search/pref_search?pref={pref}", timeout=60).read().decode("utf-8", "ignore")
    for code, label in re.findall(r'<a href="/search/pref_search/department/(\d+)[^"]*">([^<]+)</a>', s):
        if name in label:
            print(code, label.strip())


def main():
    if sys.argv[1:2] == ["--find"]:
        return find(*sys.argv[2:4])
    today = date.today().isoformat()
    path = os.path.join(ROOT, "data/admissions/keinet.json")
    ids = targets(sys.argv[1:])
    old = keep_others(path, ids)
    res = {"_meta": {
        "source": "河合塾 Kei-Net 大学検索システム（https://search.keinet.ne.jp/）",
        "notes": [
            "border は「学部学科ランク」（高1・2向け）。全統模試で合格可能性50%の偏差値。2027年度入試の予想。",
            "students・progress は Kei-Net が大学ポートレート（私立）／大学基本情報（国立）から作成した表。",
            "selection は総合型選抜と公募制の学校推薦型選抜のみ。指定校推薦は含まない。",
        ],
        "retrieved": old["_meta"]["retrieved"],  # 個別に取り直した大学は universities 側の retrieved が優先
    }, "universities": old["universities"]}
    for uid in ids:
        code = CODES[uid]
        u = {"code": code, "retrieved": today}
        s = get(code, PAGES["border"])
        u["border"] = parse_border(s)
        u["border_by_method"] = parse_border_by_method(s)
        u["border_url"] = f"{BASE}/{code}/{PAGES['border']}"
        s = get(code, PAGES["students"])
        u["students"], u["students_year"] = parse_students(s)
        u["students_url"] = f"{BASE}/{code}/{PAGES['students']}"
        s = get(code, PAGES["progress"])
        u["progress"], u["progress_year"] = parse_progress(s)
        u["progress_url"] = f"{BASE}/{code}/{PAGES['progress']}"
        for k in ("ao", "rec"):
            s = get(code, PAGES[k])
            u[k] = parse_selection(s) if s else []
            u[k + "_url"] = f"{BASE}/{code}/{PAGES[k]}" if s else None
        res["universities"][uid] = u
        print(uid, len(u["border"]), len(u["students"]), len(u["progress"]), len(u["ao"]), len(u["rec"]))
    os.makedirs(os.path.join(ROOT, "data/admissions"), exist_ok=True)
    json.dump(res, open(path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
