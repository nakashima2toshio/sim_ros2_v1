# CLAUDE.md

このファイルは、このリポジトリで作業する Claude 向けの共通の前提である。
agents と skills はここを参照する。同じ内容を他のファイルに繰り返し書かない。

## 1. プロジェクト

**実機を使わず、Mac 1 台と Docker のシミュレーションだけで ROS 2 を学ぶ学習プロジェクト**（`sim_ros2_v1`）。
全体像は [README.md](README.md)、演習の一覧と順番は [docs/learning_plan.md](docs/learning_plan.md)。

| 項目 | 内容 |
|---|---|
| ROS 2 | Jazzy Jalisco |
| シミュレータ | turtlesim（前半）→ Gazebo Harmonic（後半、コマンドは `gz sim`） |
| 実装言語 | Python（rclpy）のみ。C++ は扱わない |
| 実行環境 | Docker Compose（macOS Apple Silicon） |
| 演習 | 6 ステージ・28 本（P01〜P28） |

## 2. 学習プロジェクトとしての約束

- **演習のコードは学習者が自分で書く。** 頼まれない限り、演習の成果物（`ros2_ws/src/` のノード、
  launch、URDF、設定など）を Claude が実装しない。
- 質問やエラーの相談には、原因の切り分け方と確かめるコマンドを示す。答えのコードは求められたときに出す。
- 環境（`docker-compose/`・`scripts/`）と文書（`docs/`・`lessons/`）の作成・修正は、依頼に応じて行う。

## 3. コマンドを実行する場所

| 場所 | プロンプト | 使えるもの |
|---|---|---|
| Mac（ホスト） | `...@Mac sim_ros2_v1 %` | `./scripts/*.sh`、`git`、`uv` |
| コンテナ | `root@ros2:/workspace/ros2_ws#` | `ros2`、`colcon`、`gz` |

```bash
./scripts/up.sh        # コンテナを起動
./scripts/sh.sh        # コンテナに入る
./scripts/build.sh     # colcon build（パッケージ名を付けると、そのパッケージだけ）
./scripts/down.sh      # 停止（ビルド成果物は残る）
```

- 文書に書くコマンドは、どちらで打つかが分かるように書く。
- コンテナ名は `sim_ros2_v1_ros2`、compose ファイルは `docker-compose/docker-compose.yml`。
- GUI はブラウザで `http://localhost:6080/vnc.html`。

## 4. 構成

| 場所 | 内容 | 状態 |
|---|---|---|
| `ros2_ws/src/` | 自作の ROS 2 パッケージ | P05〜P27 を作成済み（`sim_nodes_py`・`sim_interfaces`・`sim_bringup`・`sim_description`・`sim_gazebo`・`sim_control`・`sim_navigation`） |
| `docs/` | 計画・環境・リファレンス | あり |
| `lessons/` | 演習の手順書 | 全 28 演習を作成済み（一覧は [lessons/README.md](lessons/README.md)） |
| `tools/` | ROS に依存しない解析ツール | P27 の `bag_reader`・`report` を作成済み |
| `tests/` | `tools/` のテスト | 作成済み（`uv run python -m pytest tests`） |
| `web/` | P28 の Web アプリケーション（`backend/` と `frontend/`） | 作成済み |

**ROS に依存する処理（`ros2_ws/src/`）と、純粋な計算（`tools/`）を分ける**
（[セットアップガイド 8.3](docs/setup_guide.md#83-ros-依存--非依存の分離方針)）。
ホスト側のコードは `rclpy` を import しない。

## 5. 文書の規約

- 日本語で書く。
- Mermaid は黒背景・白文字。flowchart は末尾に
  `classDef default fill:#000,stroke:#fff,color:#fff` を置き、サブグラフは `fill:#1a1a1a` にする。
- 版や日付の変更履歴を持つ文書は、直したら履歴を足す。
- **期待される結果（ノード名・ログの文言など）は推測で書かない。** 実機かソースで確かめ、どちらかを書く。
- **見出しに英数字の ID（`<a id="..."></a>`）を埋め込まない。** PyCharm のプレビューで別ファイルの
  見出しへ飛べないのは PyCharm 側のバグである
  （[トラブルシューティング 3.5](docs/troubleshooting.md#35-pycharm-のプレビューで別ファイルの見出しへジャンプしない)）。

## 6. Git

- 作業は `claude/<topic>` ブランチで行い、PR を作って `master` に取り込む。
- CI は無い。マージ前の確認は手元で行う（`ros2-git` スキル）。
- `.env` と `.idea/` はコミットしない。

## 7. スキル

| スキル | 使う場面 |
|---|---|
| `ros2-lessons` | 演習の手順書（`lessons/`）を作る・直す |
| `ros2-docs` | モジュールやノードの仕様書、`docs/` の文書を書く |
| `ros2-tests` | テストの実行・修正、テスト仕様書を書く |
| `ros2-git` | ブランチ・コミット・PR |
