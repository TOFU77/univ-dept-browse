---
name: add-university
description: univ-dept-browse（学部カタログ）に大学や学部・学科を追加する。登録、基礎データ、カリキュラム、解説と強み、関心占いの束ね方、公開までの手順。「○○大学を追加して」と言われたときに使う。
---

# 大学を追加する

作業はリポジトリ `univ-dept-browse` の直下で行う。機械的な処理は script に任せ、判断が要るところ（★）だけに時間を使う。
どこまで済んだかは、いつでも次で分かる。

```
scripts/publish_data.sh --no-check && python3 scripts/university_status.py <大学id>
```

## 1. 登録

1. ★ 大学公式の学部一覧から、学部・学科・URLを集める。募集停止の学科と通信課程は載せない。学科の代わりに専攻・メジャー・プログラムを1件にするのは、入試か学ぶ内容がはっきり分かれるときだけ（例: 武蔵美の油絵2専攻、電通大の15プログラム、ICUのメジャー）。そのときは `unit_note` に一言書く。
2. Kei-Net の大学コードを調べる: `python3 scripts/keinet_fetch.py --find <名前の一部> <都道府県番号>`
3. `python3 scripts/university_add.py --template > /tmp/new.json` に書き込む。★ `group` は学ぶ内容で `data/groups.json` の37グループから選ぶ（既存校の振り分けは `notes/department-groups.md`）。グループは増やさない。増やしたいときはユーザーに確認する。
4. `python3 scripts/university_add.py /tmp/new.json --dry-run` → 問題なければ `--dry-run` を外す。

登録済みの大学に学部・学科を足すときも同じ（同じidを書けば、無い分だけ足される）。

## 2. 基礎データ

1. `scripts/university_fetch.sh <大学id>`: 偏差値・入試科目・選抜型入試・学生数・進学率（Kei-Net）と科研費（KAKEN）。ほかの大学の値は変わらない。接続できないホストは環境の設定で許可が要る。
2. ★ 就職先の業種（学部別の人数か割合）
   - 国立: 大学ポートレート（portraits.niad.ac.jp）の学部ページのURLにあるコードを `data/employment/sources.json` の `portraits` に書く。
   - 私立: 大学公式の資料を `data/employment/industries-official.csv` に転記し、資料の説明を `sources.json` の `note` に書く。学科単位の値は faculty 列を「学部|学科」にする。
   - `python3 scripts/employment_build.py` で反映。
3. ★ 男女別の学生数が Kei-Net に無いときは、大学公式の値を `data/admissions/students-official.csv` に書く。
4. ★ 2015年以降の新設・改組・募集停止を `data/research/reorganizations.json` に書く（大学公式の発表だけ）。
5. 学科名や募集単位が Kei-Net と合わない場合だけ、`scripts/link_admissions.py` に大学ごとの対応を足す（例: 東大の科類、東京外大の言語別募集）。別の課程の値で埋めない。対応を足したら、取り違えを防ぐ確認も `check_catalog.py` に足す。

出典の決まりは `notes/data-policy.md`。使ってよいのは大学公式と、そこに挙げた公的・中立な情報源だけ。

## 3. カリキュラム

`university_add.py` が、該当するグループの `data/curriculum/{group}.json` に空の枠を作っている。学科ごとの調べ方と記入はスキル `curriculum-concepts` の 2〜3。

- ★ 新しい概念を作る前に、同じグループの `concepts` を見て、あるものを使う。ほかのグループに同じ中身の概念があれば、同じid・同じ文にそろえる。
- 必修を確認できないときは `weak_tags` に専門領域・授業例を入れ、`note` に理由を書く。

## 4. 解説・強み・小区分

新しい概念だけに書く。`scripts/publish_data.sh --no-check` を回すと用語集に空の行ができ、`university_status.py` に残りが出る。

- ★ `data/curriculum/concept-glossary.csv` の explanation・social・strengths（2〜3個）
- ★ `data/taxonomy/concept-kaken-overrides.csv` の codes（履修の仕組みなら空の行を書く）

書き方の基準は `notes/glossary-standards.md`。

## 5. 関心占いの束ね方

1. `scripts/publish_data.sh --no-check` → `python3 scripts/explore_candidates.py` で、新しい概念に近い既存カードと共通の強みを見る。
2. ★ 束ねるか単独にするかを決め、`docs/explore/curriculum-topics.json` に書く。基準は `notes/explore-folding.md`。要点は、内容が近く共通の強みが2つ以上なら束ね、特徴のある学びは束ねない。束ねるために強みを付け替えない。
3. `node scripts/check_explore.cjs --update` で記録し、`git diff scripts/explore-baseline.json` の件数が判定どおりか確かめる。`--update` は検査を通すために使わない。判定を終えてから使う。

## 6. 公開

1. `python3 scripts/university_status.py <大学id>` の残りをなくす。公式資料で確認できない項目は `--accept` で `data/known-gaps.json` に記録し、★ `reason` を手で書く。
2. `scripts/publish_data.sh` が「検査はすべて合格」で終わること。
3. `git diff` で、既存の大学の値が意図せず変わっていないか見る。特色はグループ内の相対比較なので、学科が増えたグループでは既存学科の特色が入れ替わることがある。
4. スマホ幅とPC幅で、追加した大学の詳細と占いを開いて確かめる（`cd docs && python3 -m http.server`）。
5. 文書の校数・学科数（README.md、CLAUDE.md、`notes/progress.md` の「いまの状態」）を直し、progress.md に収録の判断・資料・束ね方の判定表を書く。画面に制作メモは出さない。
6. main に直接 commit・push（PRは作らない）。GitHub Pages の deploy が成功したことを確かめる。

## 大学ごとに script を直さなくてよいもの

大学の設定は `data/universities.json`（Kei-Netコード、KAKENの機関名、国公私立）に集めてある。画面の国公立・私立の説明、表示順（`university_order.py`）、グループ一覧、検査の対象は、ここから自動で決まる。
