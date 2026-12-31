---
name: ros2-git
description: >-
  sim_ros2_v1 のブランチ・コミット・PR の運用と、マージ前に手元で行う確認。
  ブランチを作る、コミットする、PR を作る・マージするときに使う。このリポジトリに CI は無い。
---

# Git 運用スキル

## 流れ

`claude/<topic>` ブランチ → コミット → PR → `master` へマージ。

- CI も自動マージも無い（`.github/` が無い）。**確認は手元で行う。**
- コミット・push・PR の作成・マージは、依頼されたときだけ行う。
- マージ済みのブランチは使い回さず、`origin/master` から作り直す。
- コミットメッセージと PR は日本語で、何を・なぜ変えたかを書く。

## コミット前の確認

変えたものに応じて行う。実行できなかった確認は、「していない」と書く。

| 変えたもの | 確認 | 場所 |
|---|---|---|
| Python（ホスト側） | `uv run ruff check .`、`uv run python -m compileall -q <path>` | Mac |
| `tools/`・`tests/`（作成後） | `uv run python -m pytest tests -q` | Mac |
| `ros2_ws/src/` | `colcon build --symlink-install` → `colcon test` → `colcon test-result --verbose` | コンテナ |
| `scripts/*.sh`・`entrypoint.sh` | `bash -n <file>` | Mac |
| `docker-compose/` | `docker compose -f docker-compose/docker-compose.yml config -q` | Mac |
| 文書 | リンク先のファイルと見出しがあるか、Mermaid が黒背景か | — |

`ruff` は依存に入っていない。使えない場合は、入れるかどうかを利用者に確認する。

## コミットしないもの

`.env`、`.idea/`、`ros2_ws/build|install|log/`、`bags/`（いずれも `.gitignore` 済み）。
`git add -A` の後は `git status` で確かめる。
