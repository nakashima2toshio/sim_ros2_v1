# P25 Nav2 の起動と設定 ★5

| 項目 | 内容 |
|---|---|
| ステージ | S5 自律移動 |
| 難易度 / 目安 | ★5 / 10 時間 |
| 使うもの | P19・P20 の `sim.launch.py`、P24 で作った地図、Nav2（導入済み）、RViz2、ブラウザ（noVNC） |
| 作るもの | `sim_navigation` に、Nav2 の設定ファイル `config/nav2_params.yaml` と `launch/navigation.launch.py` |
| 前提 | [P24](P24_slam.md) の地図 `maps/maze.yaml` があること。[P17](P17_lifecycle_node.md) の状態遷移と、[P20](P20_sim_time.md) の `use_sim_time` |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P25 |
| 対応する公式チュートリアル | ROS 2 のチュートリアルには無い（[Nav2 公式](https://docs.nav2.org/)） |

**目的:** 地図の上で目標を指定し、経路を計画させ、障害物を避けながら自律移動させる。

Nav2 は、自分でプログラムを書かなくても動く。難しいのは、**どこで止まっているかを見分けること**と、
**数百行の設定から、変えるべき数か所を見つけること**である。この演習では、その 2 つを順に練習する。

**ファイルは自分で書く。** 本書は、条件・使う部品・段階的なヒントまでを示す。launch の完成形は載せない。

本書のコマンドの出力と数値は、このプロジェクトと同じイメージのコンテナ（Nav2 1.3.13、Gazebo Sim 8.15.0）で、
P19 の条件を満たす迷路とロボットを動かして確かめた。確かめ方と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：Nav2 の全体像と、ターミナル](#0-準備nav2-の全体像とターミナル)
1. [Step 1 既定の設定のまま起動する](#step-1-既定の設定のまま起動する)
2. [Step 2 初期位置を教える](#step-2-初期位置を教える)
3. [Step 3 目標を与えて走らせる](#step-3-目標を与えて走らせる)
4. [Step 4 costmap を読む](#step-4-costmap-を読む)
5. [Step 5 設定を自分のロボットに合わせる](#step-5-設定を自分のロボットに合わせる)
6. [Step 6 地図に無い障害物を置く](#step-6-地図に無い障害物を置く)
7. [Step 7 行けない目標を与える](#step-7-行けない目標を与える)
8. [Step 8 ros2_control と組み合わせる（任意）](#step-8-ros2_control-と組み合わせる任意)
9. [到達確認](#到達確認)
10. [うまくいかないとき](#うまくいかないとき)
11. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：Nav2 の全体像と、ターミナル

### 0.1 Nav2 は、分担して働くノードの集まりである

```mermaid
flowchart LR
    G["目標<br/>（RViz2 など）"] --> BT["bt_navigator<br/>全体の進行役"]
    M["map_server<br/>地図を配る"] --> PL["planner_server<br/>地図全体の経路"]
    AM["amcl<br/>地図の中の現在位置"] --> PL
    BT --> PL
    BT --> CO["controller_server<br/>経路に沿った速度"]
    BT --> BH["behavior_server<br/>行き詰まったときの動作"]
    CO --> VS["velocity_smoother<br/>速さと加速の上限"]
    VS --> CM["collision_monitor<br/>ぶつかる前に減速"]
    CM --> R["/cmd_vel → ロボット"]
classDef default fill:#000,stroke:#fff,color:#fff
class G,BT,M,AM,PL,CO,BH,VS,CM,R default
```

P21 の `obstacle_avoider` は、1 つのノードで「見る・判断する・動かす」をすべて行った。
Nav2 はそれを分けている。だから、動かないときは**どの担当で止まったか**を先に見る。

速度の指令は、`/cmd_vel_nav` → `/cmd_vel_smoothed` → `/cmd_vel` と、3 つのトピックを順に通る。

### 0.2 地図を使うための TF

P24 では、`slam_toolbox` が `map → odom` を送っていた。この演習では、地図はもう出来ているので、
**`amcl`** が、LiDAR と地図を見比べて `map → odom` を送る。**2 つを同時に動かさない。** 送り手が 2 つになってしまう。

### 0.3 ターミナル

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | RViz2 の画面を見る・操作する |
| **エディタ** | Mac で PyCharm | ファイルを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | シミュレータ |
| **ターミナル B** | Mac で `./scripts/sh.sh` | Nav2 と RViz2 |
| **ターミナル C** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に `./scripts/up.sh` を実行する。
コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

本書の座標は、P19 の条件を満たす迷路（6 m 四方。仕切りは x = 1 と x = −1）の例である。
**自分の迷路に合わせて、目標の座標を読み替える。** ロボットは原点から出発する。P24 で、出発した場所から地図を作り始めていれば、
地図の原点も同じ場所になる。

---

## Step 1 既定の設定のまま起動する

### 1.1 設定ファイルを写す

Nav2 の付属の設定は、約 470 行ある。**自分で一から書かず、付属の `nav2_params.yaml` を写して、必要な所だけ変える。**
この Step では、写すだけで 1 文字も変えない。**ターミナル C** で実行する。

```bash
cp /opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml src/sim_navigation/config/
```

「差分だけを書いた短いファイル」にしないのは、付属の launch が、設定ファイルを 1 つしか受け取らないためである。
書かなかった項目は、このファイルの値ではなく、プログラムに埋め込まれた既定値になる。
代わりに、何を変えたかは `diff` でいつでも見られる（Step 5）。

> **ウェブの記事の設定を写さない。** 版が違うと、項目の名前やプラグイン名の書き方が違う
> （[Humble と Jazzy の違い](../docs/humble_jazzy_diff.md)）。写すのは、**今入っている版に付いてきたもの**にする。

### 1.2 launch の条件

`sim_navigation/launch/navigation.launch.py` を書く。

| # | 条件 |
|:-:|---|
| 1 | 引数 `map`（既定は `sim_navigation` の `maps/maze.yaml`）で、使う地図を選べる |
| 2 | 引数 `rviz`（既定 `true`）を `false` にすると、RViz2 を出さない |
| 3 | `nav2_bringup` の `bringup_launch.py` を取り込み、地図・自分の設定ファイル・シミュレーション時間を渡す |
| 4 | `nav2_bringup` の `rviz_launch.py` を取り込む。これにもシミュレーション時間を渡す |
| 5 | シミュレータは含めない（別のターミナルで動かす） |

`bringup_launch.py` に渡す引数は、次の 3 つである。

| 引数 | 渡すもの |
|---|---|
| `map` | 地図の `.yaml` のパス |
| `params_file` | 自分の `nav2_params.yaml` のパス |
| `use_sim_time` | `'true'`（既定は `false`。忘れると、P20 の「1 つだけ実時間」になる） |

`package.xml` に `nav2_bringup` を `exec_depend` で足し、`setup.py` の `data_files` で `launch/`・`config/`・`maps/` が
置かれることを確かめる。

<details>
<summary>ヒント 1：取り込みの形</summary>

P19 で `gz_sim.launch.py` を取り込んだのと同じである。`FindPackageShare('nav2_bringup')` と `PathJoinSubstitution` で
パスを作り、`IncludeLaunchDescription` の `launch_arguments` に渡す。

</details>

<details>
<summary>ヒント 2：引数の値の書き方</summary>

`launch_arguments` には、辞書に `.items()` を付けて渡す。値は**文字列**なので、`True` ではなく `'true'` と書く。
地図のパスは、`LaunchConfiguration('map')` をそのまま渡せばよい。

</details>

<details>
<summary>ヒント 3：RViz2 を出すかどうか</summary>

2 つ目の取り込みに、`condition=IfCondition(LaunchConfiguration('rviz'))` を付ける（P14）。

</details>

### 1.3 起動する

**ターミナル C** でビルドする。新しいファイルを足したので、ビルドが要る。

```bash
colcon build --symlink-install --packages-select sim_navigation
```

**ターミナル A と B** で、それぞれ `source install/setup.bash` を実行してから、順に起動する。

**ターミナル A**

```bash
ros2 launch sim_gazebo sim.launch.py world:=maze gui:=false
```

**ターミナル B**

```bash
ros2 launch sim_navigation navigation.launch.py
```

Gazebo の画面を出さないのは、CPU を Nav2 と RViz2 に回すためである。ロボットの動きは RViz2 で見える。

---

## Step 2 初期位置を教える

### 2.1 起動しただけでは、準備が終わらない

**期待される結果（ターミナル B）:** ログがたくさん流れた後、次の 2 種類が繰り返され、先へ進まない。

```
[...] [WARN] [...] [amcl]: AMCL cannot publish a pose or update the transform. Please set the initial pose...
[...] [INFO] [...] [global_costmap.global_costmap]: Timed out waiting for transform from base_link to map to become available, tf error: Invalid frame ID "map" passed to canTransform argument target_frame - frame does not exist
```

**期待される結果（ブラウザ）:** RViz2 が開く。ただし、**画面の右下にはみ出した位置に出る**。付属の設定に、
その位置が書かれているためである。タイトルバーをつかんで左上へ動かすと、全体が見える。

- 地図は、もう表示されている（地図を配る `map_server` は動いている）
- 左上の `Global Status` が赤い `Error`、左下の「Navigation 2」パネルの `Navigation` と `Localization` が `unknown`

地図が右に寄っていて端が切れるときは、右上の「Views」パネルの `X`（はじめは `-5.41`）を `0` に書き換える。

`amcl` は「前にいた場所から、どう動いたか」を追いかける仕組みで、**最初にどこにいたかは、自分では分からない**。
位置が分からないので `map → odom` を送れず、`map` が無いので `global_costmap` が始められない。

### 2.2 どこで止まっているかを見る

Nav2 の主なノードは、どれも P17 のライフサイクルノードである。**`lifecycle_manager`** が、決まった順番で
全員に `configure` を頼み、それから 1 つずつ `activate` を頼んでいく。**ターミナル C** で見る。

```bash
ros2 lifecycle get /controller_server
```

```bash
ros2 lifecycle get /planner_server
```

```bash
ros2 lifecycle get /bt_navigator
```

**期待される結果**

| ノード | 表示 | 意味 |
|---|---|---|
| `controller_server` | `active [3]` | 順番が先で、終わっている |
| `planner_server` | 何も返ってこない（`Ctrl+C` で止める） | `activate` の**途中**。`map` を待っていて、返事ができない |
| `bt_navigator` | `inactive [2]` | まだ順番が来ていない |

P17 の最後に書いた「**どのノードが `active` になっていないかを見る**」が、ここで役に立つ。
止まっているのは `planner_server` で、その理由が上のログに出ている。

### 2.3 60 秒以内に教えないと、起動をあきらめる

そのまま何もせずに待つ。**期待される結果（ターミナル B）:** 待ち始めてから約 60 秒で、次の 3 行が出る。

```
[...] [ERROR] [...] [global_costmap.global_costmap]: Failed to activate global_costmap because transform from base_link to map did not become available before timeout
[...] [ERROR] [...] [lifecycle_manager_navigation]: Failed to change state for node: planner_server
[...] [ERROR] [...] [lifecycle_manager_navigation]: Failed to bring up all requested nodes. Aborting bringup.
```

**この後で初期位置を教えても、もう動き出さない。** `planner_server` も `bt_navigator` も `inactive` のままである。
RViz2 の画面は変わらず出ているので、気付きにくい。

直し方は、**ターミナル B を `Ctrl+C` で止めて、起動し直す**ことである。シミュレータはそのままでよい。

### 2.4 初期位置を教える

ターミナル B で起動し直し、**60 秒以内に**初期位置を教える。方法は 2 つある。どちらも `/initialpose` に 1 回送るだけである。

**方法 1（ブラウザ）**

1. 上の「**2D Pose Estimate**」を押す
2. 地図の上で、ロボットがいる場所（原点。赤と緑の短い線がある所）を**押したまま**、ロボットが向いている方向（右）へ引いて離す

離した瞬間に送られる。押すだけでは、向きが決まらない。

**方法 2（ターミナル C）**

```bash
ros2 topic pub --once /initialpose geometry_msgs/msg/PoseWithCovarianceStamped "{header: {frame_id: map}, pose: {pose: {orientation: {w: 1.0}}, covariance: [0.25,0,0,0,0,0, 0,0.25,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0, 0,0,0,0,0,0.07]}}"
```

位置を書いていないので (0, 0)、`w: 1.0` は「x の正の向き」である。`covariance` は**どれくらい自信が無いか**で、
0.25 は約 50 cm、最後の 0.07 は約 15 度の幅を表す。RViz2 のボタンも、ほぼ同じ値を送っている。

**期待される結果（ターミナル B、主要な行）**

```
[...] [INFO] [...] [amcl]: initialPoseReceived
[...] [INFO] [...] [lifecycle_manager_navigation]: Managed nodes are active
```

`Failed to transform initial pose in time` という警告が一緒に出ることがある。`Setting pose` が続いていれば、受け取れている。

`Managed nodes are active` は 2 回出る。初期位置を待たない地図と `amcl` の組（`lifecycle_manager_localization`）が先で、
**`lifecycle_manager_navigation` のほうが出たら、準備完了**である。

---

## Step 3 目標を与えて走らせる

### 3.1 RViz2 から

先に、左の「Displays」で **`RobotModel` にチェックを入れる**。付属の設定では外れていて、ロボットの形が見えない。

1. 上の「**Nav2 Goal**」を押す（ほかの資料にある「2D Goal Pose」と同じ役割で、Nav2 用の画面ではこの名前になっている）
2. 地図の上で、仕切りの**向こう側**を押したまま、着いたときに向いてほしい方向へ引いて離す

**期待される結果（ブラウザ）**

- 目標まで、仕切りを回り込む細い線（計画された経路）が出て、ロボットがそれに沿って動く
- 左下のパネルの `Feedback` が `active` になり、`ETA`（残り時間）と `Distance remaining`（残りの距離）が減っていく
- ロボットの周りにある**緑の点の集まり**は、`amcl` が考えている「いるかもしれない場所」である。走るうちに、だんだん狭くまとまる

走っている間は、左下に「**Cancel**」のボタンが出る。押すと、`bt_navigator` に `Goal canceled` と出て、ロボットが止まる。

### 3.2 コマンドから

同じことは、P12 と同じアクションでもできる。**ターミナル C** で実行する。

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 2.0, y: 1.0}, orientation: {w: 1.0}}}}"
```

**期待される結果（ターミナル C、最後の部分）**

```
Result:
    error_code: 0
error_msg: ''

Goal finished with status: SUCCEEDED
```

`--feedback` を付けると、残りの距離（`distance_remaining`）などが流れ続ける。P26 では、これを Python から行う。

**期待される結果（ターミナル B、主要な行）**

```
[...] [bt_navigator]: Begin navigating from current location (-0.01, 0.00) to (2.00, 1.00)
[...] [controller_server]: Received a goal, begin computing control effort.
[...] [controller_server]: Passing new path to controller.
[...] [controller_server]: Reached the goal!
[...] [bt_navigator]: Goal succeeded
```

0.1 の図のとおり、進行役の `bt_navigator` が受け取り、`controller_server` が走らせている。
`Passing new path to controller.` が何度も出るのは、走りながら経路を引き直しているためである。

`Control loop missed its desired rate` という警告が、ときどき出る。CPU が足りずに計算が間に合わなかったという知らせで、
たまに出るだけなら走りに影響しない。

### 3.3 着いた場所を確かめる

```bash
gz model -m sim_robot -p
```

**期待される結果:** 目標ちょうどではなく、**10〜20 cm ずれている**（検証では (2.09, 1.04) や (2.14, 1.01)）。
「着いた」と判断する範囲が、設定で決まっているためである。`nav2_params.yaml` の `xy_goal_tolerance`（0.25 m）と
`yaw_goal_tolerance`（0.25 rad）がそれに当たる。

> **`xy_goal_tolerance` を小さくしても、そのぶん正確に止まるとは限らない。** 0.10 にしても、着いた場所は (2.12, 1.00) で、
> ほとんど変わらなかった。ぴったり止める必要がある作業では、別の仕組み（ドッキングなど）を使う。

---

## Step 4 costmap を読む

経路を考えるとき、Nav2 は地図をそのまま使わない。**「どこを通ると、どれくらい嫌か」**を 0〜100 の数で塗った
**costmap** に変えてから使う。

| costmap | 範囲 | 使うノード | 材料 |
|---|---|---|---|
| `/global_costmap/costmap` | 地図全体 | `planner_server` | 地図 ＋ LiDAR |
| `/local_costmap/costmap` | ロボットの周り 3 m 四方 | `controller_server` | LiDAR だけ |

**期待される結果（ブラウザ）:** 壁の周りが、色の帯で塗られている。

| 色 | 意味 |
|---|---|
| 濃い紫 | 障害物そのもの |
| 水色 | ロボットの中心が入ると、ぶつかる所 |
| 赤（桃色）→ 青（薄紫） | 近いほど嫌な所。離れるほど、値が小さくなる |
| 塗られていない | 自由に通れる |

ロボットの周りの正方形だけ、色が濃い。これが `local_costmap` で、ロボットと一緒に動く。

色を数で見ると、次のようになっていた。x = 1.0 にある厚さ 0.1 m の壁から、横へ離れたときの値である。

| 壁の表面からの距離 | 0（壁の中） | 0.10〜0.20 m | 0.25 m | 0.35 m | 0.45 m | 0.65 m | 0.95 m |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 値 | 100 | 99 | 91 | 67 | 50 | 27 | 0 |

- **100**: 障害物そのもの
- **99**: ロボットの**中心**が入ると、必ずぶつかる所。`robot_radius`（0.22 m）の範囲に当たる
- **1〜98**: 通れるが、できれば避けたい所。`inflation_radius`（0.70 m）まで、離れるほど小さくなる
- **0**: 自由に通れる

ロボットの大きさを壁のほうに足しておくので、経路の計算では、ロボットを**1 つの点**として扱える。
だから、`robot_radius` が実際より小さいと、計算の上ではぶつかっていないのに、車体が当たる。

---

## Step 5 設定を自分のロボットに合わせる

### 5.1 何を変えるか

付属の設定は、別のロボットのためのものである。**自分のロボットと違う所だけ**を変える。

| 項目 | 場所（ノード名 → 項目） | 既定 | 変更後 | 理由 |
|---|---|:-:|:-:|---|
| 最高速度 | `controller_server` → `FollowPath.vx_max` | 0.5 | 0.3 | 0.5 m/s はこのロボットには速い（P19） |
| 速度の上限 | `velocity_smoother` → `max_velocity` の 1 つ目 | 0.5 | 0.3 | 上と揃える |
| ロボットの半径 | `local_costmap` と `global_costmap` → `robot_radius` | 0.22 | 0.23 | 下の計算 |
| 避ける幅 | `local_costmap` と `global_costmap` → `inflation_radius` | 0.70 | 0.45 | 迷路の通路に合わせる |
| 目標のずらし | `planner_server` → `GridBased.tolerance` | 0.5 | 0.1 | Step 7 で確かめる |

**半径の計算:** 中心は車体の中央ではなく、`base_link`（車輪の真ん中）である。P16 の車体は、そこから前に 0.20 m、
横に 0.10 m 出ている。いちばん遠い角までは √(0.20² + 0.10²) ≒ 0.224 m で、既定の 0.22 をわずかに超える。

<details>
<summary>ヒント 1：同じ名前の項目が何か所もある</summary>

`robot_radius` と `inflation_radius` は、`local_costmap` と `global_costmap` の**両方**にある。片方だけ変えると、
経路を引く側と走らせる側で、別の大きさのロボットを考えることになる。

`tolerance` は、`smoother_server` にもある。変えるのは `planner_server` の `GridBased` の中のほうである。

</details>

<details>
<summary>ヒント 2：似た行がコメントの中にもある</summary>

`xy_goal_tolerance` などは、`#` で始まる行にも書いてある。そちらを直しても、何も変わらない。

</details>

### 5.2 先に、わざと小さすぎる値を入れる

`robot_radius` を 2 か所とも **0.05**、`inflation_radius` を 2 か所とも **0.10** にする。
**ターミナル A と B** の両方を `Ctrl+C` で止め、起動し直す。`--symlink-install` でビルドしてあれば、値の変更だけなら
ビルドは要らない。初期位置を教え、Step 3.2 のコマンドで同じ目標へ走らせる。

**期待される結果（ブラウザ）:** 経路が仕切りの角をかすめ、ロボットの車体が壁すれすれを通る。
それでも `SUCCEEDED` になる。**Nav2 は、教えられた大きさのロボットがぶつからないことしか考えない。**

### 5.3 5.1 の表の値にする

表のとおりに直し、何を変えたかを確かめる。**ターミナル C** で実行する。

```bash
diff /opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml src/sim_navigation/config/nav2_params.yaml
```

**期待される結果:** 違いは **7 か所**だけである（`robot_radius` と `inflation_radius` は 2 か所ずつ）。
**この `diff` が、自分のロボットのための設定のすべて**になる。Nav2 の版が上がったときは、新しい既定の設定を写し直し、
この 7 か所だけをもう一度変えればよい。

起動し直して走らせると、既定のときより壁に近く、5.2 より離れて通る。同じ目標 (2.0, 1.0) まで走らせたときの実測は、次のとおりだった。

| 設定 | 最高速度 | 走った距離 | 車体と壁の、いちばん狭いすき間 | 時間 |
|---|:-:|:-:|:-:|:-:|
| 既定 | 0.50 m/s | 5.7 m | 54 cm | 17 秒 |
| `inflation_radius` だけ 0.30 | 0.50 m/s | 4.7 m | 21 cm | 18 秒 |
| 5.2 の小さすぎる値 | 0.50 m/s | 4.2 m | **4 cm** | 18 秒 |
| **5.1 の表の値** | 0.30 m/s | 5.1 m | 37 cm | 22 秒 |

**`inflation_radius` を大きくすると、遠回りして壁から離れる。** 大きすぎると、狭い通路の真ん中まで「避けたい所」になる。
どちらが正しいかではなく、通路の幅とロボットの大きさで決める。

> 速さの設定が 2 か所にあるのは、担当が違うためである。`vx_max` は走り方を考えるときの上限、`max_velocity` は、最後に
> 通る関所の上限である。`max_velocity` だけを 0.3 にしても、`/cmd_vel` は 0.3 を超えなかった。
> ただし、走り方を考える側は 0.5 で走れるつもりのままなので、**両方を揃える**。

---

## Step 6 地図に無い障害物を置く

地図を作ったときには無かった箱を、走る道の途中に置く。**ターミナル C** で実行する。
`-x` と `-y` は、5.3 で走った経路の上になるように選ぶ。**人が通れる幅ではなく、ロボットが通れる幅（60 cm 以上）を、横に残す。**

```bash
ros2 run ros_gz_sim create -name box -x 1.0 -y -1.7 -z 0.25 -string '<sdf version="1.10"><model name="box"><static>true</static><link name="link"><collision name="c"><geometry><box><size>0.4 0.4 0.5</size></box></geometry></collision><visual name="v"><geometry><box><size>0.4 0.4 0.5</size></box></geometry></visual></link></model></sdf>'
```

**期待される結果:** `Entity creation successful.`

出発点へ戻らせる。

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 0.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

**期待される結果:** 箱を避けて、`SUCCEEDED` になる。検証では、箱が無い行きの 5.1 m に対して、帰りは 6.8 m と遠回りし、
車体は、壁からも箱からも 36 cm 以上離れていた。

`/map` は変わっていない。変わったのは **costmap** で、LiDAR に映った箱が、その場で「障害物」として足された。
地図は「動かないもの」を、LiDAR は「いま、そこにあるもの」を教えている。

箱は、シミュレータを起動し直すと消える。

---

## Step 7 行けない目標を与える

### 7.1 地図の外

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 5.0, y: 5.0}, orientation: {w: 1.0}}}}"
```

**期待される結果（ターミナル C）:** ロボットは動かず、2 秒ほどで `error_code: 204` と `Goal finished with status: ABORTED` が返る。

**期待される結果（ターミナル B）**

```
[...] [WARN] [...] [planner_server]: GridBased plugin failed to plan from (...) to (5.00, 5.00): "Goal Coordinates of(5.000000, 5.000000) was outside bounds"
```

204 の意味は、`ros2 interface show nav2_msgs/action/ComputePathToPose` で分かる（`GOAL_OUTSIDE_MAP=204`）。

### 7.2 壁の中

目標を、仕切りの壁の真ん中 (1.0, 1.0) にする。

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 1.0, y: 1.0}, orientation: {w: 1.0}}}}"
```

**期待される結果（ターミナル C）:** 20 秒ほどかかって、`error_code: 208`（`NO_VALID_PATH`）と `ABORTED` が返る。

**期待される結果（ターミナル B、主要な行）**

```
[...] [WARN] [...] [planner_server]: GridBased plugin failed to plan from (...) to (1.00, 1.00): "Failed to create plan with tolerance of: 0.100000"
[...] [INFO] [...] [global_costmap.global_costmap]: Received request to clear entirely the global_costmap
[...] [INFO] [...] [behavior_server]: Running spin
[...] [INFO] [...] [behavior_server]: Running wait
[...] [INFO] [...] [behavior_server]: Running backup
```

すぐにはあきらめない。**costmap を消して見直す → その場で回る → 待つ → 少し下がる**と、順に試している。
この順番を決めているのが `bt_navigator` の振る舞いの木（Behavior Tree）である。
ロボットは、目標が無いのに回ったり下がったりする。故障ではない。

### 7.3 既定の tolerance では、「成功」してしまう

**ターミナル C** で、`tolerance` を一時的に既定の 0.5 に戻し、もう一度 (1.0, 1.0) を目標にする。

```bash
ros2 param set /planner_server GridBased.tolerance 0.5
```

**期待される結果:** 壁の中を目標にしたのに、今度は `SUCCEEDED` になる。`gz model -m sim_robot -p` で見ると、
目標から **40 cm ほど離れた**、壁の手前にいる（検証では (1.43, 1.01)）。

既定の 0.5 は、「目標に行けないときは、**0.5 m 以内の行ける場所**で代わりにする」という意味である。
便利なこともあるが、**成功と表示されたのに、頼んだ場所にいない**。
0.1 にしておけば、行けない目標は「行けない」と返ってくる。

---

## Step 8 ros2_control と組み合わせる（任意）

[P23](P23_ros2_control.md) を終えている場合だけ行う。**ターミナル A** で、`sim.launch.py` の代わりに P23 の launch を起動する。
Nav2 の起動・初期位置・目標の与え方は、これまでと同じである。

```bash
ros2 launch sim_control sim_control.launch.py world:=maze gui:=false
```

**期待される結果:** 目標は受け付けられ、経路も出るのに、**ロボットが 1 mm も動かない**。
約 10 秒ごとに、ターミナル B に次のエラーが出る。

```
[...] [ERROR] [...] [controller_server]: Failed to make progress
```

「進んでいない」とは言うが、理由は言わない。**ターミナル C** で、指令の型を見る。

```bash
ros2 topic info -v /cmd_vel
```

**期待される結果:** 送る側（`collision_monitor`）は `geometry_msgs/msg/Twist`、受け取る側（`diff_drive_controller`）は
`geometry_msgs/msg/TwistStamped` である。**型が違うので、同じ名前でも繋がらない**（P23）。

直すには、Nav2 の側に `TwistStamped` を出させる。`nav2_params.yaml` の**先頭**に、すべてのノードに効く `/**` の項目を作り、
`enable_stamped_cmd_vel` を `true` にする（`/**` は「どの名前のノードにも」という意味。その下は、いつもの `ros__parameters:` である）。

起動し直して、同じ目標を与える。**期待される結果:** `/cmd_vel` の型が両方とも `TwistStamped` になり、`SUCCEEDED` になる。
着いた後、ターミナル A に `Ignoring the received message ... older than the current time` が数行出ることがある。止まる間際の古い指令を捨てたという知らせで、問題ない。

> **`sim.launch.py`（DiffDrive）に戻すときは、`false` に戻す。** 今度は、`Twist` を待つ橋のほうに届かなくなる。

---

## 到達確認

次の 5 問に答えられ、RViz2 で目標を指定すると、障害物を避けて到達すれば、P25 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. Nav2 を起動して 2 分たってから初期位置を教えたが、目標を与えても動かない。何が起きているか。どう直すか。
2. `ros2 lifecycle get /bt_navigator` が `inactive [2]` だった。`bt_navigator` が悪いのか。次に何を見るか。
3. ロボットが壁の角にぶつかるのに、`SUCCEEDED` になる。どの項目を疑うか。
4. 地図に無い箱を避けられたのはなぜか。`/map` は変わったか。
5. `SUCCEEDED` なのに、頼んだ場所から 40 cm も離れていた。どの項目が関係しているか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Please set the initial pose...` が続く | 初期位置を教えていない | Step 2.4。60 秒以内に教える |
| `Failed to bring up all requested nodes. Aborting bringup.` | 60 秒以内に `map` が来なかった | ターミナル B を起動し直す |
| `Timed out waiting for transform from base_link to odom` が続く | シミュレータが動いていないか、一時停止している | ターミナル A を見る。`ros2 topic hz /odom` |
| 目標を与えても、何も起きない | `lifecycle_manager_navigation` の準備が終わっていない | Step 2.2 |
| 地図が出ない | 地図のパスが違うか、`maps/` が `data_files` に無い | `ls install/sim_navigation/share/sim_navigation/maps` |
| LiDAR の点と、地図の壁がずれている | 初期位置が違う | `2D Pose Estimate` でやり直す。何度でも教え直せる |
| 時刻のエラー（`extrapolation`）が続く | `use_sim_time` を渡していない。または、シミュレータだけを起動し直した | launch の引数を見る。両方を起動し直す（[P20](P20_sim_time.md)） |
| 設定を変えたのに、変わらない | `#` の行を直した。または `params_file` に自分のファイルを渡していない | Step 5.3 の `diff`。`ros2 param get /controller_server FollowPath.vx_max` |
| `Failed to make progress` | 指令が届いていないか、挟まって動けない | `ros2 topic info -v /cmd_vel`（Step 8）。costmap で周りを見る |
| `Control loop missed its desired rate` が大量に出る | CPU が足りない | `gui:=false` にする。RViz2 も閉じて `rviz:=false` で動かす |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) の 4 章と 6 章を参照する。

---

## 到達確認の答え

1. `planner_server` が `map` を待ちきれず、`lifecycle_manager` が起動をあきらめている。後から教えても始まらない。Nav2 を起動し直し、60 秒以内に教える。
2. 悪いとは限らない。順番に `activate` しているので、**前のどれかが止まると、後ろは `inactive` のまま**になる。`active` でない最初のノードと、そのログを見る。
3. `robot_radius` が実際より小さい。`local_costmap` と `global_costmap` の両方を見る。
4. LiDAR に映った箱が、costmap に足されたから。`/map` は変わらない。
5. `planner_server` の `GridBased.tolerance`。行けない目標を、その範囲の中の行ける場所に置き換えている。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす launch と設定を、このプロジェクトと同じイメージの検証用コンテナで動かして確認した（Nav2 1.3.13、Gazebo Sim 8.15.0。地図は、迷路の寸法から作ったもの）。Step 2〜7 の状態・ログ・エラー番号・所要時間、Step 5 の表の値（走った距離とすき間は `/odom` と壁の座標から計算。各設定 1〜2 回の走行）は実測。RViz2 の見え方・`2D Pose Estimate`・`Nav2 Goal`・`Cancel` は、1920×1080 の別の仮想画面で、マウスの操作を送って確認した。5.1 の表の設定は、P24 の条件で作った地図でも目標に着くことを確認した。Step 8 は、ros2_control を足した検証用コンテナで確認した（動かないほうは最小の構成で、直したほうは P23 の条件を満たす launch でも）。ブラウザ（noVNC）と PyCharm での操作は未確認。launch の完成形は載せない方針のため省略 |
| 2027-01-01 | P24 の条件で作った地図・5.1 の表の設定・P26 の条件を満たす `patrol` を組み合わせ、5 地点（4 地点と出発点）に到着することを確認 |
