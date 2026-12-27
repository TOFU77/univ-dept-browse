# 散策モード

学科の街を歩いて回るモードの、設計メモと素材を集めるフォルダ。**検討中で、まだ公開していない。**
カタログの「関心占い」の隣にボタンを置く予定。公開する画面は、できた段階で `docs/walk/` に作る（このフォルダは公開されない）。

| 置き場 | 中身 |
|---|---|
| [design.md](design.md) | 街の設計メモ。原則、配置、移動手段、検査の結果、未決のこと |
| [asset-request.md](asset-request.md) | ChatGPT に頼む素材の依頼書 |
| [layout/town-map.png](layout/town-map.png) | 街の配置図 |
| layout/ | 全店の座標 `town-layout.json` と、配置を作るスクリプト |
| prototype/ | 仮の絵で歩ける試作。`index.html` と、データを作る `build_data.py` |
| assets/raw/ | 受け取った素材の原本。依頼書のファイル名のまま入れ、加工しない |
| assets/ready/ | 切り分け、減色、縮小を済ませた素材 |

配置を作り直すとき: `python3 walk-mode/layout/draw.py`（座標と配置図を更新し、検査の結果を表示する）。続けて `python3 walk-mode/prototype/build_data.py` で試作のデータと分野アイコンを作る。
試作を手元で開くとき: `python3 -m http.server -d walk-mode/prototype`
