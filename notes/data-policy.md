# データ項目と出典ルール

## 基本ルール

1. 情報源は各大学の公式サイト（大学が自ら公表する情報公開ページ、入試要項、学部紹介、進路データ）を基本とする。
2. 公式サイト以外を使うのは、全大学を同じ基準で扱う公的・中立な情報源に限る。現時点で認めるもの:
   - 文部科学省「学校基本調査」（学問分野の分類）
   - 大学ポートレート（大学改革支援・学位授与機構／日本私立学校振興・共済事業団。大学自身が提出したデータ）
   - KAKEN・日本学術振興会の公表表（科研費の採択。研究の厚み）
   - 河合塾 Kei-Net （ボーダー偏差値、入試の方式と科目、選抜型入試。全大学を同じ基準で比べられるため。12/21 ユーザー決定）
3. 民間の年収ランキング、口コミサイト、まとめサイトは使わない。
4. すべての値に `source_url`（出典URL）と `retrieved`（取得日 YYYY-MM-DD）を付ける。値の年度は `year` に入れる。
5. 確認できない値は `null` にし、推測で埋めない。空欄にする理由は `data/known-gaps.json` に書く（理由のない欠けがあると検査で止まる）。大学間で集計単位が違う場合（学部単位しか公表していない等）は `unit` に明記する。

## 学問ツリー

文部科学省「学校基本調査」の学科系統分類（大分類・中分類）を骨格にする。
大分類: 人文科学、社会科学、理学、工学、農学、保健、商船、家政、教育、芸術、その他。
その下に、学ぶ内容が近い学科をまとめた37グループ（`data/groups.json`、一覧は [department-groups.md](department-groups.md)）を置く。

## 項目定義（学科または学部ごと）

| 項目 | キー | 定義 | 出典 |
|---|---|---|---|
| 大学・学部・学科名 | `university`, `faculty`, `department` | 公式名称 | 大学公式 |
| 学問分類 | `field` | 学校基本調査の大分類・中分類 | 大学公式の学科情報をもとに割当 |
| カリキュラムの特色 | `features` ほか | 必修・選択必修から抽出した概念。方法は [curriculum-concepts.md](curriculum-concepts.md) | 大学公式 |
| 選抜型入試の有無 | `admissions.selection` | 総合型選抜（ao）、学校推薦型選抜の公募制（rec）の方式名。指定校推薦は含まない | 河合塾 Kei-Net（各大学の募集要項を河合塾が整理） |
| 合格偏差値 | `admissions.border` | Kei-Net「学部学科ランク」のボーダー偏差値。学科単位がなければ学部、東大は入学時の科類。画面では2.5刻みの7段階バー | 河合塾 Kei-Net |
| 学生数・男女比 | `admissions.students` | 学部単位の在籍学生数と男女別（男女は未掲載の大学あり） | Kei-Net の表（出典は大学ポートレート／大学基本情報） |
| 進学率 | `admissions.progress` | 学士課程卒業者のうち進学者の割合（大学院以外の進学も含む）。学部単位、一部は学科単位 | Kei-Net の表（出典は大学ポートレート／大学基本情報） |
| 入試の方式と科目 | `admissions.subjects` | 一般選抜の方式ごとの教科（必須・選択）と配点の傾斜 | 河合塾 Kei-Net |
| 就職先の業種分布 | `admissions.employment` | 学部別（一部は学科別・全学）の業種別就職者の割合。元の業種名と共通13区分の両方を持つ | 大学公式の就職状況・大学ポートレート |
| 研究の厚み | `research_focus`, `national_top10` | 科研費の新規採択を中区分別に数えた、大学内の重点分野と全国上位10入り | KAKEN・JSPS |
| 新設・改組・募集停止 | `basic.reorganizations` | 2015年以降の年・内容・対象 | 大学公式 |

取得は `scripts/university_fetch.sh <大学id>`（Kei-Net と KAKEN）、学科への結合は `scripts/publish_data.sh`。Kei-Net の大学コードと KAKEN の機関名は `data/universities.json`。大学公式の男女別学生数は `data/admissions/students-official.csv`、業種は `data/employment/`（`sources.json`・`industries-official.csv` → `scripts/employment_build.py`）。

## カリキュラム体系樹

- `data/taxonomy/kakenhi_full_tree.json`: 科研費 審査区分（大区分11・中区分65・小区分306）のDAG（ユーザー提供）。1つの小区分が複数の中区分に属しうる。
- 概念と小区分の対応は `data/taxonomy/concept-kaken-overrides.csv` に手で書き、`concept-kaken.json` を生成する。画面での使い方は [tree-design.md](tree-design.md)。
- `data/taxonomy/qualifications.json`: 小区分につながる国家資格。出典は所管省庁と試験実施団体の公式ページ。選び方と書き方は [tree-design.md](tree-design.md)。

## 大学ページへのリンク

このアプリは入口で、大学の魅力は大学自身のページが伝えるべき、という方針。各学科に、学部の公式ページ、必修を確認した公式資料、KAKENの研究者検索（大学名＋特色の概念）を付ける（`scripts/build_links.py`）。

新卒年収の推計、キャッチコピー、シラバスへの個別リンクは採らなかった（[没案集](shelved-ideas.md)）。

## 研究・分析用の配布データ

`docs/data/`（https://tofu77.github.io/univ-dept-browse/data/）。作りと許諾は EPRVALCHNview に合わせる（12/26 ユーザー指示）。半導体の3サイトのデータへはテーマが違うのでリンクしない（同日 ユーザー指示）。

- 出すもの: 作者の分類、概念と解説、テーマの束ね方、対応づけ。つながりは `relations` の1表にまとめ、`basis` で根拠を分ける。
- 出さないもの: Kei-Net・大学ポートレート・KAKEN・JSPS の値、就職先の業種（上智のように二次利用を禁じる大学がある）、書き出した科目名、作業メモ、画像。
- 科研費の審査区分の番号と名称は、つながりを読むために載せるが、許諾の対象外と明記する。
- 画面用の `docs/app-data/` とは分ける。混ぜると、第三者のデータまで許諾の対象に見えるため。
