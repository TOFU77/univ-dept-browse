# univ-dept-browse プロジェクトガイド

高校生が、関東の大学の学部・学科を、分野と大学を横断して見比べられるWebアプリ。GitHub Pages で公開中（https://tofu77.github.io/univ-dept-browse/）。

## 目的

- 学問・学部の一般的なツリー構造（分野 → 系統 → 学部・学科）と、大学ごとの方向性の特色（カリキュラム）を、詳細を開く前から目に入るようにする。
- 隣接する学部まで自然に視野に入る構成にする。
- 学科の特色の主軸は「カリキュラムから抽出した、その学科ならではの共通基盤となる概念」。必修だけに絞らず、選択必修や学部共通の科目も含めて、何を学ぶ学科かの中身が分かるようにする。付加情報として公的データからの研究の厚み（科研費の分野別上位機関）と新設・改組の履歴を添える。
- 各学部で次の項目も表示する: 入試の方式と科目、選抜型入試（総合型・公募推薦）、偏差値、学生数と男女比、進学率、就職先の業種。
- 自分の関心から学びを探したい高校生には、関心占いから学科へつなぐ。

## 対象校（26校）

私立（13校）: 早稲田、慶應義塾、上智、東京理科、国際基督教（ICU）、明治、青山学院、立教、中央、法政、学習院、日本女子、武蔵野美術
国立（12校）: 東京、一橋、東京科学、筑波、千葉、横浜国立、東京学芸、東京海洋、東京農工、電気通信、東京外国語、お茶の水女子
公立（1校）: 東京都立

一覧と公式URLは `data/universities.json`。

## いまの段階と進め方

カタログ（docs/）、関心占い「よりみち学部帖」（docs/explore/）、散策モード（docs/walk/）を公開中。データを足しながら育てている。いまの状態・残っていること・決定事項は `notes/progress.md` の冒頭。

- **大学・学部・学科を追加する**: スキル `add-university`（.claude/skills/add-university/SKILL.md）
- **カリキュラムを調べる・概念を足す**: スキル `curriculum-concepts`
- **データを直したあと**: `scripts/publish_data.sh`（集計 → 書き出し → docs/ へコピー → 検査。約30秒）。就職先業種を直したときは先に `scripts/employment_build.py`
- **足りないデータを見る**: `python3 scripts/university_status.py [大学id]`、中身の概念が少ない学科は `--thin`

画面は docs/index.html と docs/explore/index.html を直接編集する。散策モードは walk-mode/prototype/ を直し、`python3 scripts/build_walk.py`（numpy と Pillow が要る）で docs/walk/ に書き出す（docs/walk/ は直接編集しない）。docs/app-data（画面用）と docs/assets は自動でコピーされ、docs/data（研究・分析用の配布データ）と docs/sitemap.xml は scripts/open_data.py が作るので編集しない。紹介ページ docs/guide/index.html の案内文は scripts/guide_page.py、分野ごとの docs/fields/ の案内文は scripts/field_pages.py を直して実行する。
制作メモ（判断理由・収集の課題）は画面に出さず notes/ とプロジェクトの memory に残す。main に直接 push する。

## データのルール（要約。詳細は notes/data-policy.md）

- 情報源は各大学の公式サイトが基本。それ以外は、全大学を同じ基準で扱う公的・中立な情報源に限る（Kei-Net、大学ポートレート、KAKEN・JSPS）。
- 値には出典URLと取得日を付ける。確認できない値は推測で埋めず、理由を `data/known-gaps.json` に書く。
- 研究用の配布データ（docs/data/）には Kei-Net など第三者のデータを入れない。公開する列は scripts/open_data.py の `tables()` に挙げた分だけ。許諾は LICENSE（CC BY-NC 4.0、プログラムと画像は対象外）。
- 特徴のある学びを、似たものにまとめて消さない（関心占いの束ね方は notes/explore-folding.md）。

## UIの方針

- メインターゲットは高校生。スマートフォンでの閲覧を基本にする。
- 画面の上下に固定のフレーム（現在地、観点タブ）、その間に動くフレーム（学科タイルと詳細）を置く。
- 観点は 体系樹／分野で見る／大学で見る／栞。選択中の学科を軸に切り替える。
- 概念は属性ラベル（専門用語）のまま並べ、口語の説明はタップしたときのポップアップで出す。
- 偏差値・学生数などは数字を前面に出さず、詳細の最上部のバーで見比べる。

## ディレクトリ

```
docs/                     公開フォルダ（GitHub Pages）。index.html=カタログ、explore/=関心占い、walk/=散策モード（自動生成）、guide/=検索から来た人への紹介と巡り方、fields/=37分野の紹介（どちらも自動生成）、app-data・assets=自動コピー、data/=研究用の配布データ（自動生成）
data/                     元データと生成物（何がどちらかは notes/architecture.md）
scripts/                  取得・集計・検査。入口は publish_data.sh、university_*.{py,sh}、explore_candidates.py
assets/                   グループ・強み・科研費小区分のアイコン、マスコット（犬の全コマと動きは mascot/dog/、ほかのアプリからも参照するのでファイル名を変えない）、配色（rampy16）
walk-mode/                散策モードの元（プログラム、設計メモ、配置図、素材）。入口は walk-mode/README.md
.claude/skills/           add-university、curriculum-concepts
notes/progress.md         いまの状態、決定事項、記録
notes/architecture.md     データの置き場、関心占いの設計
notes/data-policy.md      項目定義と出典ルール
notes/curriculum-concepts.md  学科ならではの概念の抽出方法
notes/glossary-standards.md   用語解説・強み・小区分の書き方
notes/explore-folding.md      関心占いで似た学びを束ねる基準
notes/tree-design.md          体系樹タブの設計
notes/shelved-ideas.md        没案集（いまの仕様ではない）
notes/（生成）            department-groups.md、research-summary.md、curriculum-{group}.md
```
