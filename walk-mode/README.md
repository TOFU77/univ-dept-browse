# 散策モード

学科の街を歩いて回るモードの、設計メモと素材を集めるフォルダ。**docs/walk/ で公開中（2026-12-27〜）。**
入口はカタログの「関心占い」の隣のボタン。このフォルダは元で、公開されない。

| 置き場 | 中身 |
|---|---|
| [how-it-works.md](how-it-works.md) | 動く仕組みの手引き。どのデータと絵から、WebGL で街ができるか |
| [design.md](design.md) | 街の設計メモ。原則、配置、移動手段、検査の結果、未決のこと |
| [asset-request.md](asset-request.md) | ChatGPT に頼む素材の依頼書 |
| [school-colors.json](school-colors.json) | 看板の縁に使う大学の色。26校の色名、出典、値の根拠 |
| [layout/town-map.png](layout/town-map.png) | 街の配置図 |
| [layout/bundles.py](layout/bundles.py) | 地下街の屋台の束ね方と並び（結果は `under-layout.json`）。強みの4つの群は `under_groups.py` |
| layout/ | 全店の座標 `town-layout.json` と、配置を作るスクリプト |
| prototype/ | 歩ける試作。`walk.js`=街と店内、`info.js`=学科情報の枠、`cellar.js`=歩ける地下街、`under.js`=地下街の地図と屋台の中身、`hints.js`=置物の短い話、`dog.js`=犬の動き（assets/mascot/dog からの写し）、`thick.js`=絵の厚み、`build_data.py`=データと画像を用意 |
| assets/raw/ | 受け取った素材の原本。依頼書のファイル名のまま入れ、加工しない |
| assets/prepare.py | 原本を切り分け、看板の位置を探し、縮小して assets/ready/ に書く |
| assets/sides.py | 店の側面を正面の絵から組み、屋根の高さを測る。`prepare.py` の最後にも流れる |
| assets/ready/ | 加工済みの素材と、位置の一覧 `sprites.json`（自動生成） |

配置を作り直すとき: `python3 walk-mode/layout/draw.py`（座標と配置図を更新し、検査の結果を表示する）。続けて `python3 walk-mode/prototype/build_data.py` で試作のデータを作り、画像をそろえる。
素材を差し替えるとき: `python3 walk-mode/assets/prepare.py` のあと `python3 walk-mode/prototype/build_data.py`。
試作を手元で開くとき: `python3 -m http.server -d walk-mode/prototype`

公開版 docs/walk/ へ書き出すとき: `python3 scripts/build_walk.py`（`scripts/publish_data.sh` からも呼ばれる）。three.js は `vendor/` のものを使う。
