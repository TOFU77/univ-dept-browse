"""河合塾Kei-Netの「入試科目」ページ（/{code}/general/exam_subject）から、学部・学科ごとの一般選抜の方式と科目を集める。

1方式 = 共通テスト・二次（個別）のタブのまとまり。各タブで教科ごとに
  ●必須 / ○教科内選択 / ◇他教科との選択 / △（一部選択など）
の記号と配点を取り出す。Kei-Net の記号の意味は各表の凡例どおり。

使い方: python3 scripts/keinet_subjects.py [大学id ...]（省略時は全大学。指定した大学以外の値は残す）
出力: data/admissions/keinet-subjects.json
"""
import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keinet_fetch import BASE, CACHE, CODES, keep_others, targets  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKS = set("●○◇△")
# 画面にまとめて出す教科（Kei-Net の教科名 → 表示区分）
AREA = {"外国語": "外", "英語": "外", "英語資格・検定試験": "英検", "数学": "数", "国語": "国", "理科": "理",
        "地歴・公民": "地公", "情報Ⅰ": "情", "情報": "情", "小論文": "小論", "総合問題": "総合",
        "面接": "面接", "実技": "実技", "調査書": "調査書", "本人記載書類": "書類", "その他": "その他"}


def get(code):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{code}_general_exam_subject.html")
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        with urllib.request.urlopen(f"{BASE}/{code}/general/exam_subject", timeout=120) as r:
            open(path, "wb").write(r.read())
        time.sleep(1)
    return open(path, encoding="utf-8", errors="ignore").read()


def text(s):
    s = re.sub(r"<br[^>]*>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def cells(tr):
    out = []
    for m in re.finditer(r"<(th|td)([^>]*)>(.*?)</\1>", tr, re.S):
        rs = re.search(r'rowspan="(\d+)"', m.group(2))
        body = re.sub(r'<ul class="kn-link-list">.*?</ul>', "", m.group(3), flags=re.S)  # 備考欄の案内リンク
        out.append((m.group(1), text(body), int(rs.group(1)) if rs else 1, "bg-gray" in m.group(2)))
    return out


def parse_tab(tab):
    kind = text(re.search(r'<p class="kn-ttl[^"]*">(.*?)</p>', tab, re.S).group(1))
    head = {}
    tables = re.findall(r"<tbody>(.*?)</tbody>", tab, re.S)
    if tables:
        cs = cells(tables[0])
        for i, c in enumerate(cs):
            if c[0] == "th" and i + 1 < len(cs) and cs[i + 1][0] == "td":
                head[c[1]] = cs[i + 1][1]
    subj, note, total = {}, None, None
    cur, left = None, 0
    for tr in re.findall(r"<tr>(.*?)</tr>", tables[1] if len(tables) > 1 else "", re.S):
        cs = cells(tr)
        if not cs:
            continue
        ths = [c for c in cs if c[0] == "th"]
        tds = [c for c in cs if c[0] == "td"]
        if ths and ths[0][1] == "満点":
            total = tds[0][1] if tds else None
            continue
        if ths and ths[0][1] == "備考":
            note = tds[0][1] if tds else None
            continue
        if left <= 0:
            cur, left = ths[0][1], ths[0][2]
            sub = ths[1][1] if len(ths) > 1 else ""
        else:
            sub = ths[0][1] if ths else ""
        left -= 1
        if any(c[3] for c in ths):  # 範囲・科目数の行
            if "科目数" in sub and tds and tds[0][1]:
                subj.setdefault(cur, {"marks": {}, "points": None})["count"] = tds[0][1]
            continue
        e = subj.setdefault(cur, {"marks": {}, "points": None})
        mk = tds[0][1] if tds else ""
        if mk and mk[0] in MARKS:
            e["marks"][sub or cur] = mk
        for t in tds[1:]:
            if re.search(r"\d", t[1]) and not e["points"]:
                e["points"] = t[1]
        # 教科の配点（傾斜を見るため）: 行の数値のうち最大のもの（英語 R/L の行は教科合計の列があるので最大を採る）
        nums = [int(n) for t in tds[1:] for n in re.findall(r"\d+", t[1].split("（～")[0]) if not t[1].startswith("第")]
        if nums:
            e["pts"] = max(e.get("pts") or 0, max(nums))
    subj = {k: v for k, v in subj.items() if v["marks"]}
    return {"kind": kind, "head": head, "total": total, "subjects": subj, "note": note}


def summarize(subjects):
    """教科ごとに 必須/選択 の一文字にまとめる: ● 必須（○ 教科内選択も教科としては必須）、◇ 他教科との選択（科目数が＊のものを含む）"""
    out = {}
    for k, v in subjects.items():
        a = AREA.get(k, k)
        if a == "英検":  # 英語資格の利用は方式名と備考で扱う（要約には入れない）
            continue
        ms = set(m[0] for m in v["marks"].values())
        cross = str(v.get("count") or "").startswith("＊")  # ＊ は他教科とまとめて選ぶ科目数
        s = "◇" if (cross or "◇" in ms) and "●" not in ms else ("●" if ("●" in ms or "○" in ms) else "△")
        if a not in out or out[a] != "●":
            out[a] = s
    return out


def weights(subjects):
    """教科ごとの配点（表示区分にまとめる。英語資格は除く）"""
    out = {}
    for k, v in subjects.items():
        a = AREA.get(k, k)
        if a != "英検" and v.get("pts"):
            out[a] = max(out.get(a, 0), v["pts"])
    return out


def parse(s):
    res = []
    for fm in re.finditer(r'<dt class="trigger dep_area[^"]*">(.*?)</dt>(.*?)(?=<dt class="trigger dep_area|\Z)', s, re.S):
        fac = text(fm.group(1))
        for dm in re.finditer(r'<dt class="trigger sub_area[^"]*"[^>]*>(.*?)</dt>(.*?)(?=<dt class="trigger sub_area|\Z)', fm.group(2), re.S):
            dep = text(dm.group(1))
            methods = []
            for mm in re.finditer(r'<dt class="title">(.*?)</dt>(.*?)この方式のTOPに戻る', dm.group(2), re.S):
                title = text(mm.group(1))
                n = re.search(r"（募集人員：([^）]*)）", title)
                tabs = [parse_tab(t) for t in re.split(r'<div id="tab\d?_[^"]*" class="tabcontent', mm.group(2))[1:]]
                methods.append({"name": re.sub(r"（募集人員：[^）]*）", "", title).strip(),
                                "capacity": n.group(1) if n else None, "tabs": tabs})
            res.append({"faculty": fac, "department": dep, "methods": methods})
    return res


if __name__ == "__main__":
    path = os.path.join(ROOT, "data/admissions/keinet-subjects.json")
    ids = targets(sys.argv[1:])
    old = keep_others(path, ids)
    out = {"_meta": {"source": "河合塾 Kei-Net 大学検索システム 入試科目（https://search.keinet.ne.jp/{code}/general/exam_subject）",
                     "retrieved": old["_meta"]["retrieved"],  # 個別に取り直した大学は universities 側の retrieved が優先
                     "note": "一般選抜（共通テスト利用・個別）。記号: ●必須 ○教科内選択 ◇他教科との選択。summary は教科ごとの要約（○は教科として必須なので●に含める）。"},
           "universities": old["universities"]}
    for uid in ids:
        code = CODES[uid]
        rows = parse(get(code))
        for r in rows:
            for m in r["methods"]:
                for t in m["tabs"]:
                    t["summary"] = summarize(t["subjects"])
                    t["weight"] = weights(t["subjects"])
        out["universities"][uid] = {"code": code, "url": f"{BASE}/{code}/general/exam_subject", "departments": rows,
                                    "retrieved": date.today().isoformat()}
        print(uid, len(rows), sum(len(r["methods"]) for r in rows), file=sys.stderr)
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
