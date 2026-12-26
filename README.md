# univ-dept-browse

高校生向けに、関東の大学（21校・481学科／専攻等）の学部・学科を、分野と大学を横断して見比べられるWebアプリ。

- 公開ページ: https://tofu77.github.io/univ-dept-browse/
- プロジェクトの全体像: [CLAUDE.md](CLAUDE.md)
- データ項目と出典ルール: [notes/data-policy.md](notes/data-policy.md)
- 大学を追加する手順: [.claude/skills/add-university/SKILL.md](.claude/skills/add-university/SKILL.md)
- 採用しなかった案: [notes/shelved-ideas.md](notes/shelved-ideas.md)
- 進捗と決定事項: [notes/progress.md](notes/progress.md)

## 研究・分析用データ

https://tofu77.github.io/univ-dept-browse/data/ で、学科・カリキュラムの概念・学びのテーマ・科研費の審査区分・国家資格と、その間のつながり（relations）を JSON と CSV で配布します。`scripts/publish_data.sh` が `docs/data/` と `docs/sitemap.xml` を作り、元データと照合します（作るだけなら `python3 scripts/open_data.py`、検査は `python3 scripts/check_open_data.py`）。

- 公開する列は `scripts/open_data.py` の `tables()` に挙げた分だけです。Kei-Net などの第三者のデータと作業メモは出しません。
- つながりは `basis` で、公式資料の必修から取り出したもの、選択必修や専門領域から取り出したもの、作者の判断で対応させたものを区別します。
- `scripts/open_data_core.py` は EPRVALCHNview・semi-innov-triangle・semi-tech-dashboard-draft の `open_data_core.py` と同じ内容です。直すときはすべて直します。

---

© 2026 福田徹 · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.ja)（[LICENSE](LICENSE)）
作者による分類、概念の整理と解説、対応づけ、配布用データに適用。大学の公式資料、科研費の審査区分、画面だけで使う第三者のデータ、画像、プログラムは対象外。
