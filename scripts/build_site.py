"""公開用フォルダ docs/ を組み立てる（GitHub Pages の公開元は main の /docs）。

docs/index.html が画面の本体（直接編集する）。画面が読むデータを data/ から docs/app-data/ に、アセットを assets/ から docs/assets/ にコピーする。
研究・分析用の配布データ docs/data/ は open_data.py が作る。
データを更新したら export_catalog.py のあとにこれを実行する。

使い方: python3 scripts/build_site.py
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "docs")

FILES = [
    "data/export/catalog.json",
    "data/groups.json",
    "data/universities.json",
    "data/research/kaken-to-groups.json",
    "data/taxonomy/concept-kaken.json",
    "data/taxonomy/kakenhi_full_tree.json",
    "data/taxonomy/qualifications.json",
    "assets/kaken-icons/kakenhi_icons_index.csv",
]
DIRS = ["assets/mascot", "assets/icons", "assets/kaken-icons", "assets/strengths"]


def main():
    for d in ("app-data", "assets"):
        shutil.rmtree(os.path.join(SITE, d), ignore_errors=True)
    for f in FILES:
        dst = os.path.join(SITE, f.replace("data/", "app-data/", 1) if f.startswith("data/") else f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), dst)
    for d in DIRS:
        src = os.path.join(ROOT, d)
        for name in os.listdir(src):
            if name.lower().endswith((".png", ".csv", ".webp", ".svg")):
                os.makedirs(os.path.join(SITE, d), exist_ok=True)
                shutil.copy2(os.path.join(src, name), os.path.join(SITE, d, name))
    # ほかのアプリからも読む、犬の素材集（build.py と README は出さない）
    shutil.copytree(os.path.join(ROOT, "assets/mascot/dog"), os.path.join(SITE, "assets/mascot/dog"),
                    ignore=shutil.ignore_patterns("*.py", "*.md", "__pycache__"), dirs_exist_ok=True)
    # GitHub Pages で Jekyll の処理をさせない
    open(os.path.join(SITE, ".nojekyll"), "w").close()
    size = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(SITE) for f in fs)
    print(f"docs/ built: {size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
