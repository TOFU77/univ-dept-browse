#!/usr/bin/env bash
# 元データの変更を公開データ（docs/）まで反映し、検査する。どの元データを直したときも、これ1つでよい。
# 使い方: scripts/publish_data.sh          全部（約30秒）
#         scripts/publish_data.sh --no-check  反映だけ。未記入の学科があっても止めない（記入の途中で残作業や画面を見るとき）
# 就職先業種（data/employment/ の sources.json・industries-official.csv）を直したときは、先に employment_build.py を実行する。
set -euo pipefail
cd "$(dirname "$0")/.."
[ "${1:-}" = "--no-check" ] && export ALLOW_BLANK=1
run() { python3 "scripts/$1.py" > /tmp/publish_$1.log 2>&1 || { echo "NG $1"; tail -20 "/tmp/publish_$1.log"; exit 1; }; }

# 1. グループごとの集計（互いに独立なので並列）
ls data/curriculum/*.features.json data/curriculum/*.json | sed -E 's#.*/##; s#(\.features)?\.json$##' | sort -u \
  | grep -vxE 'strengths|cross-features|group-common' \
  | xargs -P 4 -I{} sh -c 'bash scripts/curriculum_pipeline.sh {} > /tmp/publish_{}.log 2>&1 || { echo "NG {}"; grep NG /tmp/publish_{}.log; exit 1; }'
# 2. 用語・体系樹・学部を跨いだ特色・学部共通の特色・研究・リンク
run concept_glossary_init
run concept_kaken_map
run curriculum_cross
run curriculum_group_common
run link_research
run research_summary
run build_links
# 3. 一覧の書き出し（入試の結合は一覧の学科を見るので、書き出し → 結合 → 書き出し）
run export_catalog
run link_admissions
run export_catalog
run university_order
run department_groups_report
run build_site
run build_walk
run open_data
run guide_page
run field_pages
echo "docs/ を更新しました"
[ "${1:-}" = "--no-check" ] && exit 0
# 4. 検査
python3 scripts/check_catalog.py & a=$!
python3 scripts/check_open_data.py & c=$!
node scripts/check_explore.cjs > /tmp/publish_explore.log 2>&1 & b=$!
ok=0; wait $a || ok=1; wait $b || ok=1; wait $c || ok=1
grep -v '^    at ' /tmp/publish_explore.log | tail -20
[ $ok = 0 ] && echo "検査はすべて合格" || { echo "検査で止まりました（docs/ は更新済み。直してから push する）"; exit 1; }
