---
name: ros2-docs
description: >-
  sim_ros2_v1 の仕様書と解説文書を日本語で作成・更新する。`ros2_ws/src/` のノードや `tools/` の
  モジュール仕様（`a_class_method_md_format.md` の IPO 形式）、`docs/` と README の文書、
  Mermaid 図を書くときに使う。演習の手順書は ros2-lessons、テスト仕様は ros2-tests。
---

# ドキュメント作成スキル

## 1. どれを使うか

| 対象 | 使うもの | 置き場所 |
|---|---|---|
| ノード・モジュールの仕様 | [a_class_method_md_format.md](a_class_method_md_format.md)（IPO 形式） | `docs/<package>/<module>.md` |
| 解説・手引き・README | 既存の `docs/` の書き方に合わせる | `docs/` |
| 演習の手順書 | `ros2-lessons` スキル | `lessons/` |
| テスト仕様 | `ros2-tests` スキル | `docs/` |

仕様書を書く前に、該当するフォーマット仕様を実際に読む。

## 2. 実装との突き合わせ

- 対象のソースを読んでから書く。ノード名・トピック名・型・QoS・パラメータの既定値を突き合わせる。
- 動かせる場合は `ros2 node info`・`ros2 topic info -v`・`ros2 param list` でも確かめる。
- 未作成のもの（`tools/`・`tests/`・各パッケージ）は、未作成と書く。
- 環境にあるパッケージは `docker-compose/Dockerfile` で確かめる。

## 3. 表記

- ROS 2 Jazzy、Gazebo Harmonic（`gz sim`）、Python（rclpy）。
- Humble や Gazebo Classic の書き方を混ぜない（[humble_jazzy_diff.md](../../../docs/humble_jazzy_diff.md)）。
- コマンドは、Mac とコンテナのどちらで打つかが分かるように書く。

## 4. Mermaid（黒背景・白文字）

- flowchart は末尾に次を置き、全ノードに `class <id,...> default` を付ける。
  - `classDef default fill:#000,stroke:#fff,color:#fff`
  - `classDef subgraphStyle fill:#1a1a1a,stroke:#fff,color:#fff`
  - サブグラフごとに `style <id> fill:#1a1a1a,stroke:#fff,color:#fff`
- sequenceDiagram は先頭に `%%{ init: ... }%%` を置く（書き方はフォーマット仕様の 16.5）。
  Note の背景の変数名は `noteBkgColor`。
- `stateDiagram-v2` でも `classDef` は使えるが、開始・終了の状態と、入れ子の状態（composite state）には
  効かない（Mermaid 公式文書）。PyCharm のプレビューでの表示は確かめていない。
- コードブロックの見本の中にコードブロックを書くときは、外側をバッククォート 4 個にする。
  同じ 3 個だと途中で閉じ、以降の見出しと図が崩れる。

## 5. 見出しとリンク

- 見出しに英数字の ID（`<a id="..."></a>`）を埋め込まない。リンクは GitHub の形で書く。
- PyCharm のプレビューで別ファイルの見出しへ飛べないのは PyCharm 側のバグである。
  文書を直して回避しようとしない（`docs/troubleshooting.md` 3.5）。

## 6. 仕上げ

- 版・最終更新日・変更履歴を更新する。
- 追加した文書は、README の「ドキュメント案内」に載せるかを確認する。
