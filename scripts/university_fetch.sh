#!/usr/bin/env bash
# 基礎データ（入試・学生・進路・科研費）を、指定した大学だけ取得して結合する。ほかの大学の値は残る。
# 使い方: scripts/university_fetch.sh <大学id> [大学id ...]
# 就職先の業種（data/employment/）と大学公式の男女別学生数は大学ごとに形式が違うので、手で調べて記入する。
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -gt 0 ] || { sed -n 2,4p "$0"; exit 1; }
python3 scripts/keinet_fetch.py "$@"
python3 scripts/keinet_subjects.py "$@"
python3 scripts/kaken_scrape.py "$@"
python3 scripts/kaken_aggregate.py > /dev/null
echo "done. 次: カリキュラムの記入 → scripts/publish_data.sh → python3 scripts/university_status.py $*"
