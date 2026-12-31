# 演習の手順書（lessons）

[`docs/learning_plan.md`](../docs/learning_plan.md) の演習 P01〜P28 を、**1 本ずつ手を動かして進めるための手順書**を置く。

| ドキュメント | 書いてあること |
|---|---|
| [`docs/learning_plan.md`](../docs/learning_plan.md) | **何を・どの順で学ぶか**。全 28 演習の一覧（4 章）と、各演習の目的・作るもの・到達確認（5 章） |
| `lessons/Pxx_*.md`（本ディレクトリ） | **どう進めるか**。実行するコマンド・期待される結果・到達確認の答え・うまくいかないときの対処 |

## 手順書の一覧

| ID | 演習 | ★ | 手順書 |
|:-:|---|:-:|---|
| P01 | 環境確認とノードの観察 | 1 | [P01_observe_nodes.md](P01_observe_nodes.md) |
| P02 | トピックとメッセージ型の操作 | 1 | [P02_topics_and_messages.md](P02_topics_and_messages.md) |
| P03 | サービス・パラメータ・アクションの操作 | 1 | [P03_services_params_actions.md](P03_services_params_actions.md) |
| P04 | launch・ログ・bag の操作 | 1 | [P04_launch_logs_bag.md](P04_launch_logs_bag.md) |
| P05 | パッケージの作成とビルド | 2 | [P05_create_package.md](P05_create_package.md) |
| P06 | パブリッシャ・サブスクライバ・タイマ | 2 | [P06_pub_sub_timer.md](P06_pub_sub_timer.md) |
| P07 | QoS の実験 | 2 | [P07_qos.md](P07_qos.md) |
| P08 | サービスのサーバとクライアント | 2 | [P08_service_client.md](P08_service_client.md) |
| P09 | パラメータ | 2 | [P09_parameters.md](P09_parameters.md) |
| P10 | カスタムインターフェース | 3 | [P10_custom_interfaces.md](P10_custom_interfaces.md) |
| P11 | 名前空間・リマップ | 2 | [P11_namespace_remap.md](P11_namespace_remap.md) |
| P12 | アクションのサーバとクライアント | 3 | [P12_action_server_client.md](P12_action_server_client.md) |
| P13 | Executor とコールバックグループ | 4 | [P13_executor_callback_groups.md](P13_executor_callback_groups.md) |
| P14 | launch ファイル | 3 | [P14_launch.md](P14_launch.md) |
| P15 | tf2 による座標変換 | 4 | [P15_tf2.md](P15_tf2.md) |
| P16 | URDF・xacro・RViz2 | 3 | [P16_urdf_xacro_rviz.md](P16_urdf_xacro_rviz.md) |
| P17 | ライフサイクルノード | 3 | [P17_lifecycle_node.md](P17_lifecycle_node.md) |
| P18 | テスト | 3 | [P18_testing.md](P18_testing.md) |
| P19 | Gazebo とブリッジ | 4 | [P19_gazebo_bridge.md](P19_gazebo_bridge.md) |
| P20 | シミュレーション時間 | 2 | [P20_sim_time.md](P20_sim_time.md) |
| P21 | センサ処理と制御ループ | 3 | [P21_obstacle_avoider.md](P21_obstacle_avoider.md) |
| P22 | カメラ画像処理 | 3 | [P22_color_tracker.md](P22_color_tracker.md) |
| P23 | ros2_control | 5 | [P23_ros2_control.md](P23_ros2_control.md) |
| P24 | SLAM | 3 | [P24_slam.md](P24_slam.md) |
| P25 | Nav2 の起動と設定 | 5 | [P25_nav2.md](P25_nav2.md) |
| P26 | Nav2 を Python から操作 | 3 | [P26_nav2_python.md](P26_nav2_python.md) |
| P27 | rosbag2 の記録と解析 | 3 | [P27_rosbag_analysis.md](P27_rosbag_analysis.md) |
| P28 | Web 連携 | 4 | [P28_web.md](P28_web.md) |

全 28 演習の手順書がそろっている。手元の結果と違う所を見つけたら、直して変更履歴に残す。

## 手順書の書き方

各手順書は次の構成をとる。

| 章 | 内容 |
|---|---|
| 冒頭の表 | ステージ・難易度・目安時間・対応する公式チュートリアル |
| 0. 準備 | 使う画面とターミナルの役割 |
| Step 1〜 | **実行するコマンド**と、その直後の**期待される結果**（ターミナルの表示・ブラウザの見え方） |
| 到達確認 | 答えられたら完了とする問い |
| うまくいかないとき | 症状 → 原因 → 対処の表 |
| 到達確認の答え | 最後に置く（先に見えないように） |

**期待される結果に書く値（ノード名・ログの文言など）は、推測で書かない。**
実機で確かめたか、ソースで確かめたものだけを書き、どちらで確かめたかを変更履歴に残す。
