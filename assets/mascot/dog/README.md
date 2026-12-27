# ロボット犬の素材集

散策モードの犬を、ほかのアプリからも使えるようにまとめたもの。見本: https://tofu77.github.io/univ-dept-browse/assets/mascot/dog/

```html
<script type="module" src="https://tofu77.github.io/univ-dept-browse/assets/mascot/dog/dog.js"></script>
<robo-dog anim="idle" size="120"></robo-dog>
```

| ファイル | 中身 |
|---|---|
| dog.webp | 全32コマ。8列×4段、1コマ256×256px、背景は透明。足元の高さと左右の中心をそろえてある |
| dog.json | コマの名前（frames）と動き（anims）。`steps` は [コマ番号, 長さms, 1なら左右反転] |
| dog.js | `<robo-dog>` 部品。属性は anim、size、flip、still（触っても反応しない）。`el.play('joy')` で1回だけ動かす |
| motion.js | 人に一拍遅れて付いて歩く動きの計算。描画には依存しない。`createDog` `placeDog` `stepDog` `dogView` |
| build.py | 原本（walk-mode/assets/raw/）から dog.webp と dog.json を作る |

- 部品を使わず、dog.webp と dog.json だけをゲームエンジンなどに読み込んでもよい。描かれた向きは右で、左向きは反転する。
- 動きを減らす設定の端末では、繰り返しの動きと跳ねる動きを止める。
- 直すときは build.py → `scripts/build_site.py` → `walk-mode/prototype/build_data.py` の順に流す。ファイル名と動きの名前は、ほかのアプリが読むので変えない。
- 画像は ChatGPT で生成。画像とプログラムはリポジトリの LICENSE（CC BY-NC 4.0）の対象外。
