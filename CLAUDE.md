# univ-dept-browse プロジェクトガイド

高校生が、大学の学部を「街を歩くように」ブラウズできるWebアプリ。最終的に GitHub Pages で公開する。

## 目的

- 学問・学部の一般的なツリー構造（分野 → 系統 → 学部・学科）と、大学ごとの方向性の特色（カリキュラム、キャッチコピー）を、詳細を開く前から目に入るようにする。
- 隣接する学部まで自然に視野に入る構成にする。
- 学科の特色の主軸は「カリキュラムから抽出した、その学科ならではの共通基盤となる概念（3〜5個）」。付加情報として公的データからの研究の厚み（科研費の分野別上位機関）と新設・改組の履歴を添える。
- 各学部で次の項目も表示する: 選抜型入試（総合型選抜・学校推薦型選抜）の有無、合格偏差値、男女比、修士進学率、新卒年収の幅。

## 対象校（21校）

私立（13校）: 早稲田、慶應義塾、上智、東京理科、国際基督教（ICU）、明治、青山学院、立教、中央、法政、学習院、日本女子、武蔵野美術
国立（8校）: 東京、一橋、東京科学、東京海洋、東京農工、電気通信、東京外国語、お茶の水女子

一覧と公式URLは `data/universities.json`。

## 進め方

1. データ収集: 項目と出典ルールを `notes/data-policy.md` に固定し、学部・学科一覧から集める。（済）
2. 1分野（経済・経営系）で全項目を試しに埋め、集め方を確かめる。（済）
3. 全分野に広げる。（済: 37グループ・全学科のカリキュラム概念、入試・学生・進路・就職先業種、用語解説）
4. UIの試作（スマホ基本）。（済: docs/index.html を公開中。v0.1.0 で一区切り）
5. コンテンツの拡充（いまここ）: 共通カリキュラムの概念を約3倍に増やし、他学部との比較で有意なものを選ぶ。用語解説の補充と体系樹の小区分への紐づけも行う。

進捗と決定事項は `notes/progress.md` に記録する。

## データのルール（要約。詳細は notes/data-policy.md）

- 情報源は各大学の公式サイトが基本。それ以外は、全大学を同じ基準で扱う公的・中立な情報源に限る。
- すべての値に `source_url` と `retrieved`（取得日）を付ける。確認できない値は `null` にし、推測で埋めない。
- 推計値（新卒年収）は `estimated: true` を持たせ、画面でも「推計」と明記する。

## 公開の手順

1. データを更新したら `python3 scripts/link_admissions.py && python3 scripts/export_catalog.py`
2. `python3 scripts/build_site.py` で docs/ にデータとアセットをコピー
3. 画面は docs/index.html を直接編集する。制作メモ（判断理由・収集の課題）は画面に出さず notes/ とプロジェクトの memory に残す

## UIの方針（データが揃ってから）

- メインターゲットは高校生。スマートフォンでの閲覧を基本にする。
- 画面の上下に固定のフレーム（現在地、分野ツリー、操作）を置き、その間を動くフレーム（街・路地・棚）にして、両者のバランスを取る。
- 学問分野を街区・通り、学部を通り沿いの店先として配置し、視点の揺らぎや視差で、見落としていたキャッチコピーが見え隠れする体験を目指す。
- 偏差値や年収などの数値は、学部を「手に取った」ときに見せる。

## ディレクトリ

```
CLAUDE.md                 このファイル
docs/                     公開フォルダ（GitHub Pages の公開元）。docs/index.html が画面の本体。data・assets は scripts/build_site.py でコピーする
notes/                    制作メモ・設計文書（公開しない）
notes/data-policy.md       項目定義と出典ルール
notes/progress.md          進捗ログと決定事項
data/universities.json    対象校の一覧
data/taxonomy.json        学問ツリー（学校基本調査の学科系統分類ベース）
data/groups.json          37グループ（アイコン、大分類）
data/department-groups.json 学科 → グループの対応
data/curriculum/          グループごとのカリキュラム（{group}.json）と集計結果（{group}.features.json）
scripts/                  データ取得・集計のscript（curriculum_*.py, kaken_*.py など）
.claude/skills/curriculum-concepts/ カリキュラム調査の手順（スキル）
data/research/            科研費の分野別上位機関、新設・改組の履歴
data/export/              全学科の一覧（catalog.json / catalog.csv、scripts/export_catalog.py で生成）
data/links/               学科ごとの入口リンク（学部公式ページ、カリキュラム資料、KAKENの研究者検索。scripts/build_links.py）
data/curriculum/concept-glossary.csv 概念の用語解説（explanation・social・strengths。基準は notes/glossary-standards.md）
assets/icons/             グループのアイコン
assets/kaken-icons/        科研費 小区分のアイコン（体系樹用、ユーザー提供）
data/taxonomy/            科研費 審査区分DAG（kakenhi_full_tree.json）と概念→小区分の対応（concept-kaken.json）
notes/tree-design.md       カリキュラム体系樹タブの設計
assets/palette/           アイコンのカラーパレット（rampy16、UIの配色に使う）
notes/architecture.md      置き場とアクセス設計（集めるのは大学ごと、見るのはグループごと）
notes/curriculum-concepts.md 学科ならではの概念の抽出方法
notes/glossary-standards.md 用語解説（解説・社会での役立ち）・強みラベル・体系樹の紐づけの書き方の基準
data/curriculum/strengths.json 強みラベル28個（用語ポップアップの「活かせる強み」。アイコンは assets/strengths/{id}.png、ChatGPT生成・ユーザー提供）
```
