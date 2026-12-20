#!/usr/bin/env bash
# グループの記入チェック → 特色の集計 → まとめmd生成 を一度に行う。
# 使い方: scripts/curriculum_pipeline.sh <group_id>
set -euo pipefail
cd "$(dirname "$0")/.."
g="$1"
python3 scripts/curriculum_validate.py "$g"
python3 scripts/curriculum_features.py "$g" > /dev/null
python3 scripts/curriculum_report.py "$g"
echo "done: notes/curriculum-$g.md"
