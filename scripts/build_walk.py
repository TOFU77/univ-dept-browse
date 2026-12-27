#!/usr/bin/env python3
"""散策モード（walk-mode/prototype/）を公開フォルダ docs/walk/ に書き出す。publish_data.sh から呼ばれる。

学科が増減していれば街の配置も作り直す。numpy と Pillow が要る。
"""
import hashlib, json, pathlib, re, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
WALK, SRC, OUT = ROOT / "walk-mode", ROOT / "walk-mode/prototype", ROOT / "docs/walk"
SITE = "https://tofu77.github.io/univ-dept-browse/"
CODE = ["walk.js", "cellar.js", "under.js", "hints.js", "info.js", "thick.js", "dog.js", "sky.js"]
DATA = ["walk.css", "walk-data.json", "walk-detail.json", "under.json", "sky.json"]
# 絵は公開フォルダにあるものを使い、二重に置かない
PATHS = {"kaken/kakenhi": "../assets/kaken-icons/kakenhi", "`strengths/": "`../assets/strengths/", "`icons/": "`../assets/icons/", "art/dog.webp": "../assets/mascot/dog/dog.webp"}
HEAD = """<link rel="canonical" href="%swalk/">
<meta name="description" content="関東の26大学の学科がお店になった街を歩いて、学びに出会う。地下街では、活かせる強みからカリキュラムをたどれる。">
<link rel="icon" type="image/png" sizes="32x32" href="../assets/mascot/mascot-32.png">
<link rel="icon" type="image/png" sizes="64x64" href="../assets/mascot/mascot-64.png">
<link rel="apple-touch-icon" href="../assets/mascot/mascot-180.png">
<meta name="theme-color" content="#1f2233">
""" % SITE


def once(s, a, b):
    assert s.count(a) == 1, (a, s.count(a))
    return s.replace(a, b)


def stamp():
    """プログラム・配色・データの読み込み先に版の印を付ける。端末に残った古いファイルと混ざらないようにする"""
    names = [f for f in CODE + DATA + ["art/sprites.json"] if (OUT / f).exists()]
    v = hashlib.sha256(b"".join((OUT / f).read_bytes() for f in names)).hexdigest()[:10]
    pat = re.compile(r"""(['"])((?:\./)?(?:%s))\1""" % "|".join(map(re.escape, names)))
    for f in [n for n in names if n.endswith(".js")] + ["index.html"]:
        s = (OUT / f).read_text()
        (OUT / f).write_text(pat.sub(lambda m: f"{m[1]}{m[2]}?v={v}{m[1]}", s))


def main():
    key = lambda d: (d["university"], d["faculty"], d["department"], d.get("group_id") or d.get("group"))
    cat = {key(d) for d in json.loads((ROOT / "docs/app-data/export/catalog.json").read_text())["departments"]}
    town = {key(s) for s in json.loads((WALK / "layout/town-layout.json").read_text())["shops"]}
    run = lambda p: subprocess.run([sys.executable, str(WALK / p)], check=True, stdout=subprocess.DEVNULL)
    if cat != town:
        print("学科が変わったので、街の配置を作り直します")
        run("layout/draw.py")
    run("prototype/build_data.py")
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "art").mkdir(parents=True)
    for f in CODE:
        if (SRC / f).exists():
            s = (SRC / f).read_text()
            for a, b in PATHS.items():
                s = s.replace(a, b)
            s = s.replace("`art/${n}.webp`", "(n==='dog'?'../assets/mascot/dog/dog.webp':`art/${n}.webp`)").replace(SITE, "../")
            (OUT / f).write_text(s)
    for f in DATA:
        if (SRC / f).exists():
            shutil.copy(SRC / f, OUT)
    for f in (SRC / "art").iterdir():
        if f.name not in ("dog.webp", "r_check.webp"):
            shutil.copy(f, OUT / "art")
    shutil.copytree(WALK / "vendor", OUT / "vendor")
    h = (SRC / "index.html").read_text()
    h = once(h, "<title>散策モード 試作</title>", "<title>散策モード｜学部カタログ</title>")
    i = h.index('<meta name="claude:search"')
    h = h[:i] + HEAD + h[h.index("\n", i) + 1:]
    i = h.index('"three":"') + 9
    h = h[:i] + "./vendor/three.module.js" + h[h.index('"', i):]
    (OUT / "index.html").write_text(h.replace(SITE + '"', '../"').replace(SITE + "walk/", SITE + "walk/"))
    stamp()
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"docs/walk built: {size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
