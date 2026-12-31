---
name: ros2-tests
description: >-
  sim_ros2_v1 のテストの実行・修正と、テスト仕様書の作成。colcon test や pytest が失敗する、
  launch_testing や ament の lint を扱う、テストを追加する、`a_test_md_format.md`（SAE 形式）で
  テスト仕様書を書くときに使う。
---

# ROS 2 テストスキル

演習のテスト（P18 など）は学習者が自分で書く（`CLAUDE.md` 2 章）。頼まれていなければ、
失敗の原因と確かめ方を示すにとどめる。

## 1. 2 つの層

| 層 | 対象 | 置き場所 | 実行場所 |
|---|---|---|---|
| ホスト | `tools/`（`rclpy` を使わない） | `tests/`（未作成） | Mac |
| コンテナ | `ros2_ws/src/` のパッケージ | 各パッケージの `test/` | コンテナ |

## 2. 実行

```bash
# Mac（tests/ を作った後）。python -m を付けないと tools が見つからないことがある
uv run python -m pytest tests -q
```

```bash
# コンテナ（/workspace/ros2_ws）
colcon build --symlink-install
colcon test --packages-select <pkg>
colcon test-result --verbose
```

⚠️ **`colcon test` は、テストが失敗しても終了コードが 0 のことがある。**
必ず `colcon test-result --verbose` の結果で判断する。

## 3. テストの種類

| 種類 | 道具 | 対象 |
|---|---|---|
| 単体 | pytest | ノードから切り出した計算・判定の関数 |
| 結合 | `launch_testing` | launch でノードを起動し、トピックが流れること |
| lint | `ament_flake8`・`ament_pep257`・`ament_copyright` | コードの書き方 |

- ロジックは関数に切り出し、`rclpy` なしで試せるようにする。
- ノードそのものを試す場合は、`rclpy.init()` と `rclpy.shutdown()` をフィクスチャで対にする。
- 結合テストは固定の `sleep` に頼らず、期限つきで条件が満たされるのを待つ。
- 開いている他のノードと混線すると結果が変わる。実行前に `ros2 node list` で確かめる。

## 4. 修正の原則

- テストが失敗したら、まずテストとコードのどちらが誤りかを確かめる。通すためにテストを弱めない。
- 回帰テストは、**修正前のコードで失敗すること**を確かめる。
- 直したのに結果が変わらないときは、ビルド漏れと `source install/setup.bash` を疑う。

## 5. テスト仕様書

同じフォルダの [a_test_md_format.md](a_test_md_format.md) を読んでから書く。

- 中心は SAE（Setup-Action-Expected）の表。
- 実際のテストコードを読み、クラス名・ケース名・件数を突き合わせる。件数を盛らない。
- 置き場所は `docs/`。
