# P26 Nav2 を Python から操作 ★3

| 項目 | 内容 |
|---|---|
| ステージ | S5 自律移動 |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | P19 の迷路ワールド、P25 の `navigation.launch.py`、エディタ、ブラウザ（noVNC） |
| 作るもの | 複数の地点を順に回るノード `patrol`。途中で中断もできる |
| 前提 | [P25](P25_nav2.md) で、RViz2 からゴールを指定するとロボットが着くこと。[P12](P12_action_server_client.md) のアクション |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P26 |
| 対応する公式チュートリアル | ROS 2 の公式には無い。Nav2 公式の Simple Commander API |

**目的:** 自律移動を、Python のアプリケーションから指示する。
P25 では、人が RViz2 をクリックして行き先を決めた。ここからは、**プログラムが決める**。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力とエラー文は、このプロジェクトと同じイメージのコンテナ（Nav2 1.3.13、rclpy 7.1.12）で、
条件を満たすノードと、わざと間違えたノードを動かして確かめた。Nav2 は既定の設定で動かした。
位置や秒数は手元では違う。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：ターミナルを揃える](#0-準備ターミナルを揃える)
1. [Step 1 Nav2 の準備ができるのを待つ](#step-1-nav2-の準備ができるのを待つ)
2. [Step 2 1 つの地点へ行く](#step-2-1-つの地点へ行く)
3. [Step 3 4 つの地点を回って戻る](#step-3-4-つの地点を回って戻る)
4. [Step 4 途中でやめる](#step-4-途中でやめる)
5. [Step 5 やめた後に、もう一度動かす](#step-5-やめた後にもう一度動かす)
6. [Step 6 行けない地点を混ぜる](#step-6-行けない地点を混ぜる)
7. [Step 7 followWaypoints と比べる](#step-7-followwaypoints-と比べる)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：ターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | RViz2 で動きを見る |
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | シミュレータを動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | Nav2 を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | `patrol` を動かす |
| **ターミナル D** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に `./scripts/up.sh` を実行する。
コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。4 つとも、先に `source install/setup.bash` をしておく。

この演習では、次の 2 つを**何度も起動し直す**。本書で「**A と B を起動し直す**」と書いたら、両方を `Ctrl+C` で止め、
A、B の順に打ち直すことである。

**ターミナル A**

```bash
ros2 launch sim_gazebo sim.launch.py world:=maze gui:=false
```

**ターミナル B**

```bash
ros2 launch sim_navigation navigation.launch.py rviz:=true
```

**いまはまだ、どちらも起動しない。**

---

## Step 1 Nav2 の準備ができるのを待つ

### 1.1 BasicNavigator とは

Nav2 は、たくさんの**アクションとサービスの集まり**である。RViz2 でゴールを指定する操作も、裏では `navigate_to_pose` という
アクションを頼んでいる。P12 で書いたクライアントを、そのまま書いてもよい。

その面倒な部分をまとめたのが、`nav2_simple_commander` の **`BasicNavigator`** である。

```mermaid
flowchart LR
    P["patrol（自分で書く）"] --> B["BasicNavigator<br/>（ノードでもある）"]
    B -->|"/initialpose"| A["amcl"]
    B -->|"アクション navigate_to_pose"| N["bt_navigator"]
    B -->|"アクション follow_waypoints"| W["waypoint_follower"]
    W -->|"アクション navigate_to_pose"| N
classDef default fill:#000,stroke:#fff,color:#fff
class P,B,A,N,W default
```

**`BasicNavigator` は `Node` の子クラス**で、メソッドの中で自分で `spin` する。
だから、`rclpy.spin(...)` は書かない。上から順に命令を並べる、**ふつうの Python のプログラム**の形になる。

### 1.2 条件

`sim_nodes_py` に、実行名もノード名も `patrol` のプログラムを作る。まずは準備を待つだけである。

| # | 条件 |
|:-:|---|
| 1 | 出発点（`map` の x=0、y=0、向き 0°）を、ロボットの初期位置として知らせる |
| 2 | Nav2 が動ける状態になるまで待つ |
| 3 | 位置と向き（度）から `PoseStamped` を作る処理を、**関数に分ける**。この後、何度も使う |
| 4 | `package.xml` に `nav2_simple_commander` と `geometry_msgs` を `exec_depend` で書く |

| API | 役割 |
|---|---|
| `BasicNavigator('patrol')` | `nav2_simple_commander.robot_navigator` にある。引数はノード名 |
| `setInitialPose(pose)` | 初期位置を 1 回送る。RViz2 の「2D Pose Estimate」と同じこと |
| `waitUntilNav2Active()` | `amcl` と `bt_navigator` が **active** になるまで待つ（P17 のライフサイクル） |
| `get_clock().now().to_msg()` | `header.stamp` に入れる時刻 |

<details>
<summary>ヒント 1：PoseStamped の作り方</summary>

`header.frame_id` は `map`。位置は `pose.position.x` と `.y`。
向きは P15 と同じく四元数で、平面の上なら `z = sin(角度/2)`、`w = cos(角度/2)` だけでよい。
`math.sin` に渡すのは度ではなくラジアンである。

</details>

<details>
<summary>ヒント 2：全体の順番</summary>

`rclpy.init()` → `BasicNavigator` を作る → 初期位置 → 待つ → ログ → `destroy_node()` → `rclpy.shutdown()`。

</details>

`setup.py` の `entry_points` に `patrol` を足し、**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

### 1.3 動かす

**A と B を起動する。** 数秒待ってから、**ターミナル D** で状態を見る。

```bash
ros2 lifecycle get /amcl
```

```bash
ros2 lifecycle get /bt_navigator
```

**期待される結果:** `amcl` は `active [3]` なのに、`bt_navigator` は `inactive [2]` で止まっている。
P25 で RViz2 から初期位置を指定するまで動かなかったのと、同じ状態である。**ターミナル B** には、次の行が繰り返し出ている。

```
[WARN] [...] [amcl]: AMCL cannot publish a pose or update the transform. Please set the initial pose...
[INFO] [...] [global_costmap.global_costmap]: Timed out waiting for transform from base_link to map to become available, ...
```

`amcl` が初期位置を知らないと `map → odom` の TF が出ない。TF が無いとコストマップが起動を終えられず、
その後に起動する `bt_navigator` も、**順番が来ないまま待ち続ける**。

**ターミナル C** で動かす。

```bash
ros2 run sim_nodes_py patrol --ros-args -p use_sim_time:=true
```

**期待される結果:** `Setting initial pose`・`Publishing Initial Pose`・`Waiting for amcl_pose to be received` の 3 行が何度か
続いた後、次の行が出て終わる（A と B が起動済みなら、10 秒前後）。

```
[INFO] [...] [patrol]: Nav2 is ready for use!
```

`bt_navigator` も `active [3]` になっている。**初期位置を知らせたことで、止まっていた起動が最後まで進んだ。**

### 1.4 初期位置を知らせないとどうなるか

`setInitialPose(...)` の行を消し、**A と B を起動し直して**、もう一度動かす。

**期待される結果:** 意外にも、同じように `Nav2 is ready for use!` まで進む。

`waitUntilNav2Active()` は、待っている間に**自分が覚えている初期位置を送り続ける**。何も渡していなければ、
それは **x=0、y=0、向き 0°** である。たまたま出発点と同じなので、動いてしまっただけである。
ロボットが別の場所にいたら、嘘の位置を教えることになる（Step 5 で体験する）。

次に、`waitUntilNav2Active()` も消して、代わりに Step 2 の `goToPose` を先に試すと、こうなる。

```
[INFO] [...] [patrol]: Navigating to goal: 0.0 -2.0...
[ERROR] [...] [patrol]: Goal to 0.0 -2.0 was rejected!
```

**準備ができていない Nav2 は、仕事を断る。** 確かめたら、2 行とも元に戻す。

---

## Step 2 1 つの地点へ行く

### 2.1 条件

| # | 条件 |
|:-:|---|
| 1 | 準備ができたら、x=0.0、y=−2.0、向き 0° へ行く |
| 2 | 移動中、**3 秒に 1 回ほど**、残りの距離をログに出す |
| 3 | 終わったら、成功・失敗・キャンセルのどれだったかをログに出す |
| 4 | 頼みを断られたら、待たずにその旨をログに出す |

| API | 役割 |
|---|---|
| `goToPose(pose)` | 頼む。引き受けられたら `True`、断られたら `False` を**返す**（例外は出ない） |
| `isTaskComplete()` | 終わったか。**0.1 秒だけ待ちながら `spin` し**、終わっていなければ `False` |
| `getFeedback()` | 最後に届いた途中経過。まだ無ければ `None` |
| `getResult()` | `TaskResult` の `SUCCEEDED`・`CANCELED`・`FAILED`・`UNKNOWN` のどれか |

P12 で書いたクライアントと並べると、次のようになる。

| P12 で自分で書いたもの | `BasicNavigator` |
|---|---|
| `send_goal_async` ＋ 引き受けの確認 | `goToPose` |
| `feedback_callback` | `getFeedback` |
| `get_result_async` ＋ `status` | `isTaskComplete` と `getResult` |
| `cancel_goal_async` | `cancelTask`（Step 4） |

<details>
<summary>ヒント 1：待つ形</summary>

`while not ...isTaskComplete():` の中で、途中経過を見る。`isTaskComplete()` が 0.1 秒待つので、`time.sleep()` は要らない。

</details>

<details>
<summary>ヒント 2：残りの距離</summary>

`getFeedback()` が返すものの `distance_remaining`（m）である。最初は `None` なので、確かめてから使う。
ほかに `current_pose`・`estimated_time_remaining`・`number_of_recoveries`（引っかかって回復動作をした回数）も入っている。

</details>

> ⚠️ **`goToPose` の戻り値を捨てない。** 断られたとき、`isTaskComplete()` はすぐ `True` を返す。
> `getResult()` は `UNKNOWN` か、**1 つ前の仕事の結果**を返す。前が成功なら、行っていないのに成功に見える。

### 2.2 動かす

ビルドし、**A と B を起動し直してから**、**ターミナル C** で 1.3 と同じコマンドを打つ。

**期待される結果（ターミナル C、日本語の部分は例）**

```
[INFO] [...] [patrol]: Navigating to goal: 0.0 -2.0...
[INFO] [...] [patrol]: 地点1: 残り 1.85 m
[INFO] [...] [patrol]: 地点1: 残り 0.50 m
[INFO] [...] [patrol]: 地点1 に到着
```

**期待される結果（ブラウザの RViz2）:** 経路の線が引かれ、ロボットがそれに沿って進む。

着いた位置は、ぴったりではない。既定の設定では、目標から 0.25 m・0.25 ラジアン以内に入れば着いたことになる（P25）。

### 2.3 use_sim_time を付け忘れたら

`-p use_sim_time:=true` を付けずに動かしても、**この演習ではロボットは動く。**
出てくるのは、**ターミナル B** の警告だけである。

```
[WARN] [...] [amcl]: Failed to transform initial pose in time (Lookup would require extrapolation into the future.  Requested time 1798736075.773400 but the latest data is at time 4.964000, ...
```

初期位置に書いた時刻が、シミュレーションの時刻と食い違っている（P20）。動いたからといって、放っておかない。
自分で TF を引いたり、時刻で経過を測ったりした時点で壊れる。**S4 以降のノードには、いつも付ける。**

なお、付けていても、この警告が時刻の小さな値で何度か出ることがある。初期位置が TF より少しだけ早く届いたためで、無視してよい。

---

## Step 3 4 つの地点を回って戻る

### 3.1 条件

| # | 条件 |
|:-:|---|
| 1 | 下の 4 地点を順に回り、最後に出発点（0.0, 0.0, 0°）へ戻る |
| 2 | 着くたびに、どの地点に着いたかをログに出す |
| 3 | 行けない地点があっても**そこで終わらず**、次へ進む。最後に、行けなかった地点の一覧を出す |
| 4 | 地点は、コードの先頭に**一覧として**まとめる。処理の中に数字を散らさない |

| 地点 | x | y | 向き |
|:-:|:-:|:-:|:-:|
| 1 | 0.0 | −2.0 | 0° |
| 2 | 2.0 | 1.0 | 90° |
| 3 | 0.0 | 2.0 | 180° |
| 4 | −2.0 | −1.0 | −90° |

この地点は、6 m 四方で、仕切りが x=1（y が −1〜3）と x=−1（y が −3〜1）にある迷路に合わせてある。
P19 で違う形の迷路を作った人は、**壁から 0.5 m 以上離れた場所**を 4 つ選び直す。RViz2 の「Publish Point」で地図をクリックし、
**ターミナル D** の `ros2 topic echo /clicked_point` で座標を読める。

<details>
<summary>ヒント：分け方</summary>

「1 つの地点へ行き、結果を返す」関数を作る（Step 2 の中身がそのまま入る）。
巡回は、その関数を一覧の数だけ呼ぶ `for` になる。結果が `SUCCEEDED` でなければ、名前をリストに足す。

</details>

### 3.2 動かす

**A と B を起動し直してから**、**ターミナル C** で動かす。

```bash
ros2 run sim_nodes_py patrol --ros-args -p use_sim_time:=true
```

**期待される結果（ターミナル C、抜粋。日本語の部分は例）**

```
[INFO] [...] [patrol]: 地点1 に到着
[INFO] [...] [patrol]: Navigating to goal: 2.0 1.0...
[INFO] [...] [patrol]: 地点2 に到着
[INFO] [...] [patrol]: Navigating to goal: 0.0 2.0...
[INFO] [...] [patrol]: 地点3: 残り 7.19 m
[INFO] [...] [patrol]: 地点3 に到着
[INFO] [...] [patrol]: Navigating to goal: -2.0 -1.0...
[INFO] [...] [patrol]: 地点4 に到着
[INFO] [...] [patrol]: Navigating to goal: 0.0 0.0...
[INFO] [...] [patrol]: 出発点 に到着
[INFO] [...] [patrol]: 巡回おわり。行けなかった地点: []
```

確認時は、1 周に約 1 分半かかった。地点 2 から 3 は、直線なら 2.2 m だが、仕切りを回り込むので 7 m ほど走る。
**経路は Nav2 が考えるので、自分のコードに壁のことは何も書いていない。**

本当に戻ったかは、**ターミナル D** で確かめる。

```bash
gz model -m sim_robot -p
```

**期待される結果:** 位置が原点の近く（確認時は x=0.08、y=0.03）。

---

## Step 4 途中でやめる

### 4.1 そのまま Ctrl+C を押す

Step 3 のプログラムを動かし、**移動中に** **ターミナル C** で `Ctrl+C` を押す。

**期待される結果:** 長いエラーが出てプログラムは終わるが、**ロボットは止まらない。** いま向かっている地点まで行く
（確認時は、`Ctrl+C` を押した後も 15 秒ほど走り、地点に着いて止まった）。

P12 の Step 5 と同じである。**頼んだ側がいなくなっても、サーバは仕事を続ける。**
turtlesim の亀と違い、本物のロボットなら事故になる。

### 4.2 条件

| # | 条件 |
|:-:|---|
| 1 | 移動中に `Ctrl+C` が押されたら、いまの仕事をキャンセルする |
| 2 | キャンセルが済むのを待ち、結果をログに出してから終わる |
| 3 | 残りの地点へは進まない |

| API | 役割 |
|---|---|
| `cancelTask()` | いまの仕事に「やめて」と頼む。種類（`goToPose`・`followWaypoints` など）を問わない |

<details>
<summary>ヒント 1：どこに書くか</summary>

巡回の全体を `try` で包み、`except KeyboardInterrupt:` で受ける。
頼んだ後は、`isTaskComplete()` が `True` になるまで待ってから `getResult()` を見る。

</details>

<details>
<summary>ヒント 2：止まったり止まらなかったりする</summary>

P12 の Step 5.3 と同じ落とし穴である。`rclpy.init()` のままだと、`Ctrl+C` で通信のほうが先に閉じる。
確認時は、**同じコードで結果が毎回違った**。ロボットが走り続けた回もあれば、
ロボットは止まったのにプログラムが返事を待ったまま終わらない回もあった。

直し方も P12 と同じ。`rclpy.init()` に `signal_handler_options=SignalHandlerOptions.NO` を渡し、最後に自分で閉じる。

</details>

### 4.3 確かめる

**期待される結果（ターミナル C、最後の行は例）:** ロボットがその場で止まり、次のように出て終わる。

```
^C[INFO] [...] [patrol]: Canceling current task.
[INFO] [...] [patrol]: 中断した（CANCELED）
```

**ターミナル B** には、受けた側のログが出る。

```
[INFO] [...] [bt_navigator]: [navigate_to_pose] [ActionServer] Client requested to cancel the goal. Cancelling.
[INFO] [...] [bt_navigator]: Goal canceled
[INFO] [...] [controller_server]: Cancellation was successful. Stopping the robot.
```

止まったことは、**ターミナル D** で `gz model -m sim_robot -p` を 2 回打ち、値が同じことで確かめられる。

---

## Step 5 やめた後に、もう一度動かす

### 5.1 そのまま動かす

迷路の右側（地点 2 の近く）まで行ったところで中断する。**A と B は起動し直さず**、もう一度 `patrol` を動かす。

**期待される結果（ブラウザの RViz2）:** ロボットの絵が、**出発点へ瞬間移動する。** LiDAR の点は、地図の壁と重ならなくなる。

**期待される結果（ターミナル C）:** それでも、ログは「到着」と言う。

確認時の数字は次のとおりだった。x=2.1、y=1.0 で止まった状態から起動し直し、地点 1（0.0, −2.0）へ向かわせている。

| 見る場所 | x | y |
|---|:-:|:-:|
| Nav2 が思っている位置（`/amcl_pose`） | 0.13 | −1.61 |
| 本当の位置（`gz model -m sim_robot -p`） | 2.26 | −1.06 |

**プログラムは最初に「いま出発点にいる」と教えている。** それが嘘なら、Nav2 は嘘の位置から経路を引く。
「到着」は、**Nav2 がそう思っている**という意味でしかない。

### 5.2 条件

| # | 条件 |
|:-:|---|
| 1 | パラメータ `set_initial_pose`（真偽値、既定 `true`）を足す |
| 2 | `false` なら、初期位置を**一切送らず**、Nav2 の準備だけを確かめて巡回を始める |

<details>
<summary>ヒント：setInitialPose を呼ばないだけでは足りない</summary>

Step 1.4 で見たとおり、`waitUntilNav2Active()` は、自分でも初期位置を送ることがある。
送るのは、引数 `localizer` が `'amcl'`（既定）のときだけである。**`localizer='robot_localization'`** を渡すと、
`amcl` と初期位置の確認を飛ばし、`bt_navigator` が動いているかだけを待つ。

</details>

### 5.3 確かめる

**A と B を起動し直し**、もう一度途中で中断してから、次のように動かす。

```bash
ros2 run sim_nodes_py patrol --ros-args -p use_sim_time:=true -p set_initial_pose:=false
```

**期待される結果:** RViz2 のロボットは動かず、**止まった場所から**巡回を始める。

| 場面 | `set_initial_pose` |
|---|:-:|
| A と B を起動した直後（ロボットは出発点にいる） | `true` |
| Nav2 が自分の位置を知っているとき | `false` |
| 位置がずれてしまったとき | RViz2 の「2D Pose Estimate」で直してから `false` |

---

## Step 6 行けない地点を混ぜる

### 6.1 地図の外

地点 2 を `(5.0, 5.0)` に変えて動かす。

**期待される結果:** 地点 2 は**すぐに** `FAILED` になり、残りの地点は回る。最後に、行けなかった地点の一覧に載る。
理由は、**ターミナル B** に出ている。

```
[WARN] [...] [planner_server]: GridBased plugin failed to plan from (0.14, -1.61) to (5.00, 5.00): "Goal Coordinates of(5.000000, 5.000000) was outside bounds"
[ERROR] [...] [bt_navigator]: Goal failed
```

`getResult()` で分かるのは `FAILED` までである。理由の番号は、アクションの Result の `error_code` に入っている（確認時は `204`）。
番号の意味は、**ターミナル D** で調べられる。

```bash
ros2 interface show nav2_msgs/action/ComputePathToPose
```

**期待される結果:** `uint16 GOAL_OUTSIDE_MAP=204` の行がある。

<details>
<summary>ヒント：error_code の取り出し方</summary>

専用のメソッドは無い。`BasicNavigator` が持つ Future（属性 `result_future`）の `.result()` が、P12 で受け取ったものと同じ形で、
その `.result` が `NavigateToPose` の Result である。

</details>

### 6.2 壁の中

地点 2 を、仕切りの中の `(1.0, 1.0)` に変えて動かす。

**期待される結果:** `FAILED` に**ならず、「到着」と出る。** 本当の位置を見ると、仕切りの横で止まっている
（確認時は x=1.37、y=1.07。目標まで 0.37 m）。

経路を考える `planner_server` は、目標に行けないと、**その周り 0.5 m 以内で行ける場所**を代わりに選ぶ
（`nav2_params.yaml` の `GridBased` の `tolerance`）。目標を少し外しても動くように、という親切な設計である。

| 起きたこと | `getResult()` |
|---|---|
| 目標の近くに着いた | `SUCCEEDED` |
| 目標には行けないが、0.5 m 以内の場所に着いた | **`SUCCEEDED`** |
| 地図の外で、経路を作れなかった | `FAILED` |

**「成功」は「頼んだ場所にぴったりいる」ではない。** ずれが困る仕事なら、着いた後に自分で距離を確かめる。

確かめたら、地点を元に戻す。

---

## Step 7 followWaypoints と比べる

Nav2 には、地点の一覧を**まとめて 1 回で頼む**方法もある。別のプログラムで試す（名前は自由。例: `patrol_wp`）。

| # | 条件 |
|:-:|---|
| 1 | 3 地点 `(0.0, −2.0)`・`(5.0, 5.0)`・`(0.0, 0.0)` を、`followWaypoints` で一度に頼む |
| 2 | `current_waypoint` が変わるたびに、ログに出す |
| 3 | 最後に、`getResult()` と、Result の `missed_waypoints` を出す |

| API | 役割 |
|---|---|
| `followWaypoints(poses)` | `PoseStamped` のリストを渡す。待ち方は `goToPose` と同じ |
| Feedback の `current_waypoint` | いま向かっている地点の番号（**0 から**） |
| Result の `missed_waypoints` | 行けなかった地点の一覧。それぞれ `index` と `error_code` を持つ |

**期待される結果（例）**

```
[INFO] [...] [patrol_wp]: Following 3 goals....
[INFO] [...] [patrol_wp]: current_waypoint=0
[INFO] [...] [patrol_wp]: current_waypoint=1
[INFO] [...] [patrol_wp]: current_waypoint=2
[INFO] [...] [patrol_wp]: TaskResult.SUCCEEDED missed=[(1, 204)]
```

**1 つ行けなかったのに、全体は `SUCCEEDED` である。** 成功したかどうかは、`missed_waypoints` が空かどうかで判断する。
（`waypoint_follower` の `stop_on_failure` を `true` にすると、1 つ失敗したところで打ち切る。既定は `false`。）

| 比べる点 | `goToPose` を順に呼ぶ | `followWaypoints` |
|---|---|---|
| 次の地点を決めるのは | 自分のプログラム | Nav2 の `waypoint_follower` |
| 途中経過 | 残りの距離が分かる | 地点の番号だけ |
| 着いた後に別の処理を挟む | 自由に書ける | Nav2 側のプラグインで行う |
| 頼んだ後にプログラムが消えたら | いまの地点に着いて終わる | **残りの地点も最後まで回る** |
| 向いている仕事 | 結果を見て行き先を変える | 決まった順に回るだけ |

最後から 2 番目の行に注意する。`followWaypoints` では、`cancelTask()` を忘れたときの影響が大きくなる。

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

`patrol` を起動するだけで、ロボットが 4 地点を巡回して出発点へ戻り、次の 5 問に答えられれば、P26 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. 初期位置を知らせないと、`bt_navigator` が active にならない。間で何が止まっているか。
2. `patrol.py` に `rclpy.spin(...)` が無いのに、途中経過が届くのはなぜか。
3. 移動中のプログラムを `kill -9` で止めた。ロボットはどうなるか。`Ctrl+C` のときに止めるには、何を 2 つ書くか。
4. 中断した場所から `patrol` を起動し直したら、「到着」と出るのに、ロボットは違う場所にいた。なぜか。
5. `getResult()` が `SUCCEEDED` だった。`goToPose` と `followWaypoints` のそれぞれで、まだ疑うべきことは何か。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `amcl/get_state service not available, waiting...` が続く | Nav2 が動いていない | ターミナル B を見る。A を先に起動する |
| `Waiting for amcl_pose to be received` が何秒も続く | シミュレータが動いておらず、`/scan` か TF が来ない | ターミナル A と、`ros2 topic hz /scan` を見る |
| `Goal to ... was rejected!` | Nav2 が active になっていない | `waitUntilNav2Active()` を先に呼ぶ（Step 1.4） |
| 1 歩も動かずに、次々と「到着」や `UNKNOWN` が出る | `goToPose` が断られたのに、戻り値を見ていない | Step 2.1 の注意 |
| `Ctrl+C` の後もロボットが走る | キャンセルしていない。または通信が先に閉じた | Step 4 |
| `Ctrl+C` の後、プログラムが終わらない | 通信が閉じた後に、返事を待っている | Step 4.2 のヒント 2。もう一度 `Ctrl+C` を押す |
| RViz2 のロボットが急に出発点へ飛ぶ | 動いた後に初期位置を送った | `set_initial_pose:=false`（Step 5） |
| 地点へ向かわず、壁の前で行ったり来たりする | 位置がずれている | RViz2 で LiDAR の点と壁が重なっているか見る。「2D Pose Estimate」で直す |
| `TF_OLD_DATA` が続く | シミュレータだけを起動し直した | A と B の両方を起動し直す（P20 Step 7） |
| 向きが逆、または 57 倍ずれている | 度のまま `sin`・`cos` に入れた | ラジアンに直す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) の 4 章と 6 章を参照する。

---

## 到達確認の答え

1. `amcl` が `map → odom` の TF を出せない。`global_costmap` が `map` への変換を待ったまま起動を終えられず、
   その後ろに並んでいる `bt_navigator` を起動する順番が来ない。
2. `BasicNavigator` のメソッドが、中で `spin` しているからである。待っている間は `isTaskComplete()` が 0.1 秒ずつ `spin` し、
   その間に途中経過と結果が届く。
3. いま向かっている地点まで走り続ける。`Ctrl+C` で止めるには、`except KeyboardInterrupt:` で `cancelTask()` を呼ぶことと、
   `Ctrl+C` で通信が先に閉じないように `SignalHandlerOptions.NO` を渡すことが要る。
4. 起動時に「出発点にいる」という嘘の初期位置を送ったからである。Nav2 は、ずれた位置のまま経路を引き、ずれた位置で「着いた」と判断する。
5. `goToPose` は、目標に行けないとき、近くの別の場所に着いても `SUCCEEDED` になる。着いた位置を確かめる。
   `followWaypoints` は、行けない地点があっても `SUCCEEDED` になる。`missed_waypoints` を確かめる。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たすノードと、わざと間違えたノードを、このプロジェクトと同じイメージの検証用コンテナで動かして確認した（Nav2 1.3.13、画面なしの Gazebo、`nav2_bringup` の既定の設定、`maze` ワールド）。4 地点の巡回、初期位置を送らないときの状態、`use_sim_time` の有無、`Ctrl+C` でのキャンセルの有無、中断後の起動し直し、地図の外と壁の中の地点、`followWaypoints`（頼んだ側を途中で強制終了しても残りを回り切ること）は実測。`BasicNavigator` の動きはソースでも確認した。`goToPose` が断られた後に `getResult()` が前の結果を返すことと、`stop_on_failure` の動きは、ソースで確認しただけである。地図は迷路の寸法から作ったものを使い、P24 で保存した地図と P25 の `navigation.launch.py` では、次の行のとおり後から確認した。RViz2 とブラウザ（noVNC）での見え方、「Publish Point」での座標の読み取り、PyCharm での操作も未確認 |
| 2027-01-01 | P24 の条件で作った地図と、P25 の条件を満たす launch・設定（P25 の 5.1 の値）で、5 地点（4 地点と出発点）を回り切ることを確認 |
