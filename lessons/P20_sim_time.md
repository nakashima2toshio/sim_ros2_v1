# P20 シミュレーション時間 ★2

| 項目 | 内容 |
|---|---|
| ステージ | S4 シミュレーションと制御 |
| 難易度 / 目安 | ★2 / 2 時間 |
| 使うもの | P19 の `sim_gazebo`（Gazebo・ブリッジ・launch）、ブラウザ（noVNC） |
| 作るもの | 時刻を出力するノード `clock_check`。`/clock` の橋渡しと、`use_sim_time` の一括設定 |
| 前提 | [P19](P19_gazebo_bridge.md) の `sim.launch.py` でロボットが動くこと、[P15](P15_tf2.md) の `lookup_transform` |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P20 |
| 対応する公式チュートリアル | 独立した章は無い |

**目的:** シミュレーション内の時刻と実際の時刻の違いを理解し、正しく揃える。
揃っていないと、S4〜S5 で原因の分かりにくいエラーに悩まされる。この演習では、それを先にわざと起こす。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力とエラー文は、このプロジェクトのコンテナ（rclpy 7.1.12、tf2_ros_py 0.36.22、
ros_gz_bridge 1.0.24、Gazebo Sim 8.15.0）で、条件を満たすノードを動かして確かめた。
時刻や位置の値は、手元では違う。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：ターミナルを揃える](#0-準備ターミナルを揃える)
1. [Step 1 clock_check を書く](#step-1-clock_check-を書く)
2. [Step 2 Gazebo なしで use_sim_time を試す](#step-2-gazebo-なしで-use_sim_time-を試す)
3. [Step 3 /clock を橋渡しする](#step-3-clock-を橋渡しする)
4. [Step 4 Gazebo を一時停止する](#step-4-gazebo-を一時停止する)
5. [Step 5 launch でまとめて設定する](#step-5-launch-でまとめて設定する)
6. [Step 6 わざと 1 つだけ実時間にする](#step-6-わざと-1-つだけ実時間にする)
7. [Step 7 時刻が 0 に戻るとき](#step-7-時刻が-0-に戻るとき)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：ターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | Gazebo の画面（Step 3 から） |
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | Gazebo を動かす（Step 3 から） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | 実時間のノードを動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | シミュレーション時間のノードを動かす |
| **ターミナル D** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に `./scripts/up.sh` を実行する。
コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

**Step 2 までは Gazebo を起動しない。** 時計の仕組みは、Gazebo が無いほうがよく見える。

---

## Step 1 clock_check を書く

### 1.1 時計は 1 つではない

ROS 2 のノードには、**どの時計を使うか**を決めるパラメータ `use_sim_time` が、最初から付いている（P09 で見た）。

| `use_sim_time` | `self.get_clock().now()` が返すもの |
|---|---|
| `false`（既定） | コンピュータの時計（実時間） |
| `true` | `/clock` トピックで届いた時刻（シミュレーション時間） |

シミュレーションは、計算が重いと実際より遅く進み、一時停止もできる。
ロボットのノードが実時間で動いていると、シミュレーションの中の出来事とずれてしまう。
そこで、シミュレータが「いまは何秒か」を `/clock` で配り、ノードはそれを自分の時計として使う。

### 1.2 条件

`sim_nodes_py` に、実行名もノード名も `clock_check` のノードを作る。

| # | 条件 |
|:-:|---|
| 1 | **実時間で** 1 秒ごとに、下の 3 つを 1 行のログに出す |
| 2 | `ros=`：`self.get_clock().now()` の値（秒、小数点以下 2 桁） |
| 3 | `wall=`：`use_sim_time` に関係のない、コンピュータの時計の値（同じ形） |
| 4 | `ticks=`：**ふつうの `create_timer`** で作った 1 秒のタイマが、これまでに動いた回数 |

タイマは 2 つになる。出力用と、回数を数えるだけのものである。

### 1.3 使う API

| API | 役割 |
|---|---|
| `self.get_clock().now()` | ノードの時計の現在時刻。`.nanoseconds` でナノ秒の整数になる |
| `rclpy.clock.Clock(clock_type=...)` | ノードとは別の時計を作る |
| `rclpy.clock.ClockType.SYSTEM_TIME` | コンピュータの時計。**`now()` で時刻を読む**のに使う |
| `rclpy.clock.ClockType.STEADY_TIME` | 途中で変更されない、経過時間用の時計。**タイマ**に使う |
| `self.create_timer(周期, 関数, clock=時計)` | そのタイマが従う時計を指定する。**省くと、ノードの時計**に従う |

<details>
<summary>ヒント 1：なぜ出力用のタイマに clock= が要るのか</summary>

`clock=` を省いたタイマは、ノードの時計で 1 秒を数える。ノードの時計が止まると、タイマも止まる。
それで出力まで止まると、「時刻が止まっている」ところが見えない。
だから、**出力用だけは、止まらない時計**に従わせる。

</details>

<details>
<summary>ヒント 2：形</summary>

- `__init__` では、回数を 0 にして、タイマを 2 つ作る
- 回数用のコールバックは、回数を 1 増やすだけ
- 出力用のコールバックは、`ros` と `wall` の 2 つの時計で `now()` を呼び、`get_logger().info(...)` を 1 回呼ぶ
- 秒にするには、`.nanoseconds` を `1e9` で割る

</details>

`setup.py` の `entry_points` に `clock_check` を足し、**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

**ターミナル B と C** の両方で、ビルドしたものを読み込む。

```bash
source install/setup.bash
```

---

## Step 2 Gazebo なしで use_sim_time を試す

### 2.1 false のとき

**ターミナル B** で動かす。`-r __node:=` は、2 つ並べるための名前の付け替えである（P11）。

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_wall
```

**期待される結果:** `ros` と `wall` が同じ値で、`ticks` は 1 ずつ増える。

```
[INFO] [...] [clock_wall]: ros=1798730581.94 wall=1798730581.94 ticks=1
[INFO] [...] [clock_wall]: ros=1798730582.94 wall=1798730582.94 ticks=2
[INFO] [...] [clock_wall]: ros=1798730583.94 wall=1798730583.94 ticks=3
```

大きな数は、1970 年からの秒数である。

### 2.2 true なのに、/clock が無いとき

**ターミナル C** で、`use_sim_time` を `true` にして動かす。**何が表示されるか、予想してから打つ。**

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_sim -p use_sim_time:=true
```

**期待される結果:** `ros` は `0.00` のまま、`ticks` も `0` のままである。**エラーも警告も出ない。**

```
[INFO] [...] [clock_sim]: ros=0.00 wall=1798730581.96 ticks=0
[INFO] [...] [clock_sim]: ros=0.00 wall=1798730582.96 ticks=0
[INFO] [...] [clock_sim]: ros=0.00 wall=1798730583.96 ticks=0
```

時刻を教えてくれる相手がいないので、時計は 0 から動かない。`create_timer` のタイマも、1 秒が経たないので一度も動かない。

> **「ノードは起動しているのに、何もしない」とき、これが原因のことがある。**
> `ros2 node list` には出るので、見落としやすい。

### 2.3 手で時計を進める

`/clock` は、ただのトピックである。自分で送ってみる。**ターミナル D** で打つ。

```bash
ros2 topic pub --once /clock rosgraph_msgs/msg/Clock "{clock: {sec: 100}}"
```

続けて、`sec` を `101`、`105` に変えて、1 回ずつ送る。

**期待される結果（ターミナル C）:** 送るたびに `ros` が変わり、次に送るまで止まっている。

```
[INFO] [...] [clock_sim]: ros=100.00 wall=1798730590.06 ticks=1
[INFO] [...] [clock_sim]: ros=100.00 wall=1798730591.06 ticks=1
[INFO] [...] [clock_sim]: ros=101.00 wall=1798730593.06 ticks=2
[INFO] [...] [clock_sim]: ros=105.00 wall=1798730595.06 ticks=3
```

- **あなたが、このノードの時計を動かしている。** シミュレータがしているのも、これと同じことである
- 101 から 105 へ 4 秒進めても、`ticks` は 1 しか増えない。時刻が飛ぶと、間の回は**まとめて 1 回**になる
- **ターミナル B** の `clock_wall` は、`/clock` の影響を受けない

### 2.4 動いているノードの設定を見る

**ターミナル D** で打つ。

```bash
ros2 param get /clock_sim use_sim_time
```

**期待される結果:** `Boolean value is: True`。`/clock_wall` に対して打つと `False` になる。

`ros2 param set /clock_wall use_sim_time true` で、動かしたまま切り替えることもできる。
試すと `clock_wall` の `ros` も止まるので、確かめたら `false` に戻す。

確かめたら、**ターミナル B と C** を `Ctrl+C` で止める。

---

## Step 3 /clock を橋渡しする

### 3.1 Gazebo の時計

**ターミナル A** で、P19 のシミュレーションを起動する。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_gazebo sim.launch.py
```

**ターミナル D** で、Gazebo 側のトピックを見る。

```bash
gz topic -l | grep clock
```

**期待される結果:** Gazebo は、もう時刻を配っている。`empty` の部分は、ワールドの名前である。

```
/clock
/world/empty/clock
```

```bash
gz topic -i -t /clock
```

**期待される結果（主要な行）:** Gazebo 側の型は `gz.msgs.Clock` である。

ROS 側にはまだ流れてこない（`ros2 topic echo --once /clock` は、何も出ないまま待ち続ける。`Ctrl+C` で止める）。

### 3.2 条件

`sim_gazebo/config/bridge.yaml` に、項目を 1 つ足す。

| # | 条件 |
|:-:|---|
| 1 | ROS 側も Gazebo 側も、トピック名は `/clock` |
| 2 | ROS 側の型は `rosgraph_msgs/msg/Clock`、Gazebo 側の型は `gz.msgs.Clock` |
| 3 | 向きは **Gazebo から ROS へ**の一方通行 |

<details>
<summary>ヒント</summary>

P19 で書いた `/scan` の項目と、同じ形である。変わるのは名前と型だけで、向きも同じになる。

</details>

**ターミナル A** を `Ctrl+C` で止め、**ターミナル D** でビルドし直す（YAML は `install/` に置かれるため）。

```bash
colcon build --symlink-install --packages-select sim_gazebo
```

**ターミナル A** で、もう一度 `ros2 launch sim_gazebo sim.launch.py` を実行する。

**期待される結果（ターミナル A）:** ブリッジのログに、次の行が増えている。

```
[ros_gz_bridge]: Creating GZ->ROS Bridge: [/clock (gz.msgs.Clock) -> /clock (rosgraph_msgs/msg/Clock)] (Lazy 0)
```

### 3.3 2 つのノードを並べる

**ターミナル B** で実行する。

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_wall
```

**ターミナル C** で実行する。

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_sim -p use_sim_time:=true
```

**期待される結果（ターミナル C）:** `ros` は、Gazebo を起動してからの秒数になる。

```
[INFO] [...] [clock_sim]: ros=7.39 wall=1798730906.34 ticks=3
[INFO] [...] [clock_sim]: ros=8.37 wall=1798730907.34 ticks=4
[INFO] [...] [clock_sim]: ros=9.36 wall=1798730908.34 ticks=5
```

**`ros` の増え方をよく見る。** `wall` が 1.00 秒進む間に、上の例では 0.98〜0.99 秒しか進んでいない。
この比を**リアルタイムファクタ**という。Gazebo の画面の**右下**に、`85.02 %` のように出ている数字がそれである。
100 % なら実時間と同じ速さで、50 % なら半分の速さになる。
検証では、同じワールドでも、画面を出すと 85〜90 % に落ちた（画面なしでは 98〜99 %）。
LiDAR やカメラを載せると計算が増えるので、さらに小さくなりうる。

コマンドで見るときは、**ターミナル D** で次を打つ。1 回ごとの値は大きく揺れるので、何度か打って見る。

```bash
gz topic -e -n 1 -t /stats | grep real_time_factor
```

```mermaid
flowchart LR
    G["Gazebo（時刻を決める）"] -->|"/clock（gz.msgs.Clock）"| B["ros_gz_bridge"]
    B -->|"/clock（rosgraph_msgs/msg/Clock）"| S["clock_sim：use_sim_time = true"]
    PC["コンピュータの時計"] --> W["clock_wall：use_sim_time = false"]
classDef default fill:#000,stroke:#fff,color:#fff
class G,B,S,PC,W default
```

---

## Step 4 Gazebo を一時停止する

**この演習の到達確認にあたる Step である。** ターミナル A・B・C は、動かしたままにしておく。

### 4.1 画面のボタンで止める

Gazebo の画面の**左下**に、丸いボタンが並んでいる。いちばん左が、一時停止と再開の切り替えである
（マウスを重ねると `Pause the simulation` と出る）。これを押す。

**期待される結果**

- ブラウザ：ボタンの絵が再生の三角（▶）に変わる
- **ターミナル C**：`ros` が同じ値のまま並び、`ticks` も増えない。`wall` は進み続ける
- **ターミナル B**：何も変わらず、`ros` も `ticks` も進み続ける

もう一度押すと再開し、`ros` は**止まったところの続きから**進む。止まっていた時間の分が飛ぶことはない。

> 💡 ボタンが見えないときは、Gazebo のウィンドウの下の端が、画面の外に出ていないかを見る。

### 4.2 コマンドで止める

画面が重いときや、画面なしで動かしているときは、サービスで止める。**ターミナル D** で、名前を調べる。

```bash
gz service -l | grep control
```

**期待される結果（主要な行）:** `/world/<ワールドの名前>/control` がある。`empty` ワールドなら、次のとおりである。

```
/world/empty/control
```

止める（1 行で打つ）。

```bash
gz service -s /world/empty/control --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean --timeout 3000 --req 'pause: true'
```

**期待される結果（ターミナル D）:** `data: true`

**期待される結果（ターミナル C）:** `ros` と `ticks` が止まり、`wall` だけが進む。**ターミナル B** は、どちらも進み続ける。

```
[INFO] [...] [clock_sim]: ros=24.43 wall=1798730924.35 ticks=20
[INFO] [...] [clock_sim]: ros=24.43 wall=1798730925.34 ticks=20
[INFO] [...] [clock_sim]: ros=24.43 wall=1798730926.34 ticks=20
```

止まっている間も `/clock` は届いている。`ros2 topic echo --once /clock` を 2 回打つと、同じ時刻が返る。
**止まっているのは配信ではなく、時刻のほうである。**

### 4.3 少しだけ進める

止めたまま、決まった回数だけ計算を進められる。

```bash
gz service -s /world/empty/control --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean --timeout 3000 --req 'pause: true, multi_step: 500'
```

**期待される結果（ターミナル C）:** `ros` が `24.43` から `24.93` へ、0.5 秒だけ進んで、また止まる。
検証に使ったワールドは 1 回の計算で 0.001 秒進むので、500 回で 0.5 秒になる
（ワールドの `max_step_size` で決まる）。

一瞬の出来事を調べたいときに使える。再開するには、`pause: false` を送る。

```bash
gz service -s /world/empty/control --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean --timeout 3000 --req 'pause: false'
```

確かめたら、**ターミナル A・B・C** を `Ctrl+C` で止める。

---

## Step 5 launch でまとめて設定する

### 5.1 全員が同じ時計を使う

ノードを 1 つ起動するたびに `-p use_sim_time:=true` を付けていると、いつか付け忘れる。
**シミュレーションで動かすときは、全部のノードを `true` に揃える。** launch の側で、まとめて設定する。

### 5.2 条件

`sim_gazebo/launch/sim.launch.py` を直す。

| # | 条件 |
|:-:|---|
| 1 | 引数 `use_sim_time` を足す。既定は `true` |
| 2 | launch で起動する**すべての ROS 2 ノード**の `use_sim_time` を、その値にする |
| 3 | ノードごとの `parameters` には書かない。**1 か所**で設定する |

| API | 役割 |
|---|---|
| `launch_ros.actions.SetParameter(name=..., value=...)` | これより**後に**起動するノード全部に、パラメータを渡す |

<details>
<summary>ヒント：置く場所</summary>

`LaunchDescription` のリストは、上から順に処理される。
引数の宣言（`DeclareLaunchArgument`）→ `SetParameter` → ノードや、ほかの launch の取り込み、の順に並べる。
`value` には、`LaunchConfiguration` で引数の値を渡す（P14）。

</details>

### 5.3 どこまで効くか

検証用の launch で確かめた、`SetParameter` の効き方である。

| ノードの置き方 | `use_sim_time` |
|---|---|
| `SetParameter` より**前**に書いた | **`False`（効かない）** |
| `SetParameter` より後に書いた | `True` |
| 後に書いた `IncludeLaunchDescription` の中にある | `True` |
| 後に書いたが、`parameters` で `False` を指定した | `False`（ノード側の指定が勝つ） |
| `GroupAction` の中に `SetParameter` を書いた | グループの中だけ `True`。外のノードは `False` |

### 5.4 確かめる

**ターミナル D** で `sim_gazebo` をビルドし直し、**ターミナル A** で起動する。

**ターミナル D** で、ノードの名前を調べてから、1 つずつ設定を見る。

```bash
ros2 node list
```

```bash
ros2 param get /robot_state_publisher use_sim_time
```

```bash
ros2 param get /ros_gz_bridge use_sim_time
```

**期待される結果:** どちらも `Boolean value is: True` になる。

`False` のノードがあれば、`SetParameter` より前に書いていないか、`parameters` で指定していないかを見る。

> launch の外から `ros2 run` で起動するノード（自分で書いた制御ノードなど）には、`SetParameter` は届かない。
> そちらには `--ros-args -p use_sim_time:=true` を付ける。

---

## Step 6 わざと 1 つだけ実時間にする

**揃っていないと何が起きるか**を見る。よく困るのは TF である。

### 6.1 条件

`clock_check` に、TF を引く機能を足す。

| # | 条件 |
|:-:|---|
| 1 | パラメータ `check_tf`（既定 `false`）を足し、`true` のときだけ下の 2〜4 をする |
| 2 | 出力のたびに、`odom` から見た `base_footprint` の、**自分の時計で 0.5 秒前**の位置を引く |
| 3 | 引けたら `tf x=...` をログに出す |
| 4 | 引けなければ、例外の名前と文言を WARN で出し、ノードは止めない |
| 5 | 自分の時計がまだ 0.5 秒より前なら、引かない |

「いま」ではなく 0.5 秒前にするのは、TF が届くまでに少し時間がかかるためである（P15 の Step 5 で確かめた）。

| API | 役割 |
|---|---|
| `rclpy.duration.Duration(seconds=0.5)` | 時間の長さ。`now()` の結果から引ける |
| `tf2_ros` の `Buffer` / `TransformListener` / `TransformException` | P15 と同じ |

<details>
<summary>ヒント：条件 5 はなぜ要るのか</summary>

`/clock` がまだ届いていないと、`now()` は 0 である。そこから 0.5 秒を引くと負の時刻になり、
`ValueError: Subtraction leads to negative time.` でノードが落ちる。
これは `TransformException` ではないので、条件 4 の `except` では捕まえられない。

</details>

`package.xml` に `tf2_ros` が無ければ足しておく。`--symlink-install` でビルドしてあれば、再ビルドは要らない。

### 6.2 揃っているとき

Gazebo（**ターミナル A**）は動かしたままにする。**ターミナル C** で実行する。

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_sim -p check_tf:=true -p use_sim_time:=true
```

**期待される結果:** 1 秒ごとに `tf x=...` が出る。
起動直後の 1 回だけ `extrapolation into the past` が出ることがある。TF を溜め始める前の時刻を引いたためで、すぐに出なくなる。

### 6.3 揃っていないとき

**ターミナル B** で、`use_sim_time` を付けずに実行する。

```bash
ros2 run sim_nodes_py clock_check --ros-args -r __node:=clock_wall -p check_tf:=true
```

**期待される結果:** 毎回、次の WARN が出て、いつまで待っても引けない。

```
[WARN] [...] [clock_wall]: ExtrapolationException: Lookup would require extrapolation into the future.  Requested time 1798730903.843064 but the latest data is at time 5.440000, when looking up transform from frame [base_footprint] to frame [odom]
```

**2 つの数字を見比べる。** 引こうとした時刻は約 18 億秒、届いている TF は約 5 秒である。
片方が実時間、もう片方がシミュレーション時間だと、桁を見ただけで分かる。

| 数字の様子 | 疑うこと |
|---|---|
| **桁がまるで違う** | `use_sim_time` が揃っていない（この Step） |
| 差が 1 秒もない | TF の到着が間に合っていない（P15 の Step 5） |

`use_sim_time` が `false` のノードを探すには、`ros2 node list` に出た名前に、`ros2 param get <ノード> use_sim_time` を順に打つ。

**ターミナル B** を `Ctrl+C` で止める。

---

## Step 7 時刻が 0 に戻るとき

シミュレーションは、何度でも最初からやり直せる。**そのとき、時刻も 0 に戻る。** 実時間では起こらないことである。

### 7.1 launch だけを起動し直す

**ターミナル C** の `clock_sim`（`check_tf` 付き）を動かしたまま、`ros` が 15 秒を超えるまで待つ。
それから、**ターミナル A** の launch だけを `Ctrl+C` で止め、もう一度起動する。

**期待される結果（ターミナル C）**

- `ros` が小さな値に戻り、また進み始める。`ticks` は、戻った時計で数え続ける
- しばらくの間、TF が届くたびに次の警告が続き、`lookup_transform` も `extrapolation into the past` で失敗する

```
[WARN] [...] []: TF_OLD_DATA ignoring data from the past for frame base_footprint at time 0.034000 according to authority default_authority
```

ノードは、**前のシミュレーションの TF を溜めたまま**である。バッファが覚えるのは最近の 10 秒ほどなので（P15）、
それより昔の時刻が付いた新しい TF を「古いもの」として捨てている。

新しい時刻が、前回の最後の時刻の 10 秒前まで追いつくと、警告は止まる
（検証では、約 11 秒まで動かしてから起動し直し、1.3 秒のところで止まった）。
**前回を長く動かしていたほど、直るまでに長くかかる。** 5 分動かした後なら、5 分近く TF が引けないことになる。

**ターミナル C** を `Ctrl+C` で止め、6.2 のコマンドで起動し直す。**期待される結果:** 警告は出ず、すぐに `tf x=...` が出る。

> **シミュレーションを起動し直したら、TF を使うノードも起動し直す。**

### 7.2 リセットのサービスは、ロボットも消してしまう

Gazebo には、起動し直さずに最初へ戻すサービスもある。**ターミナル D** で打つ。

```bash
gz service -s /world/empty/control --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean --timeout 3000 --req 'reset: {all: true}'
```

**期待される結果:** `ros` は小さな値に戻る。しかし、`tf x=...` はいつまでも出てこない。

```bash
gz model --list
```

**期待される結果:** `ground_plane` だけで、**`sim_robot` が無い**。

戻る先は「**ワールドのファイルに書いてある状態**」である。P19 の launch は、ロボットを後から `create` で置いているので、
リセットすると消える。`/odom` も `/tf` も止まる。

> ⚠️ ロボットが消えた後も、`/scan` は流れ続けていた。**`/scan` が来ていることは、ロボットがいる証拠にならない。**

このプロジェクトでは、最初からやり直したいときは、リセットではなく **launch ごと起動し直す**。

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、Gazebo を一時停止したときに `use_sim_time: true` のノードだけ時刻が止まれば、P20 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `use_sim_time` を `true` にしたノードは、時刻をどこから受け取るか。それが届かないと、`now()` とタイマはどうなるか。
2. 0.1 秒ごとに `/cmd_vel` を出すタイマを、ふつうの `create_timer` で書いた。リアルタイムファクタが 0.5 のとき、
   `use_sim_time: true` なら、実時間で何秒ごとに動くか。
3. `Requested time 1798730903.8 but the latest data is at time 5.4` というエラーが出た。原因は何か。どう確かめるか。
4. launch に `SetParameter` を書いたのに、1 つのノードだけ `use_sim_time` が `False` だった。考えられる原因を 2 つ挙げよ。
5. Gazebo の launch だけを起動し直したら、動かしたままのノードに `TF_OLD_DATA` の警告が続いた。何が起きているか。どう直すか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `ros=0.00` のまま動かない | `/clock` が届いていない | `ros2 topic info /clock` で `Publisher count` を見る。0 なら `bridge.yaml` の項目と、`sim_gazebo` の再ビルドを確かめる |
| 一時停止すると、ログ自体が止まる | 出力用のタイマが、ノードの時計に従っている | Step 1 のヒント 1。`clock=` を指定する |
| 一時停止しても、`ros` が進む | そのノードの `use_sim_time` が `false` | `ros2 param get` で確かめる |
| `gz topic -l` に出るのに、ROS 側に出ない | ブリッジの向きか、型の名前が違う | 3.2 の条件と見比べる |
| `gz service` が `data: true` を返さない | ワールドの名前が違う | `gz service -l` に出る名前で打つ |
| `InvalidParameterTypeException` … `expecting type 'BOOL'` で落ちる | `use_sim_time` に文字列を渡している | `true` / `false` を、引用符なしで書く |
| `ValueError: Subtraction leads to negative time.` で落ちる | 時刻が 0 に近いときに、引き算をしている | 6.1 の条件 5 |
| `extrapolation into the future` が続く | `use_sim_time` が揃っていない | Step 6 |
| launch を起動し直した後、`TF_OLD_DATA` が続いて TF が引けない | 前の TF が溜まったまま | Step 7.1。TF を使うノードも起動し直す |
| リセットしたら、ロボットが消えた | `create` で後から置いたものは、リセットで消える | Step 7.2。launch ごと起動し直す |
| `/clock` の時刻が、行ったり来たりする | `/clock` を配る相手が 2 つ以上いる（手で送っている、前の Gazebo が残っている） | `ros2 topic info /clock` の `Publisher count` を見て、余分なほうを止める |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `/clock` トピックから受け取る。届かないと、`now()` は 0 のまま、`create_timer` のタイマは一度も動かない。
   エラーは出ない。
2. 0.2 秒ごと。タイマはシミュレーション時間で 0.1 秒を数え、その時計は実時間の半分の速さで進むためである。
   シミュレーションの中のロボットから見れば、いつも 0.1 秒ごとになる。
3. 引いた側が実時間、TF がシミュレーション時間になっている。
   引いた側のノードに `ros2 param get <ノード> use_sim_time` を打ち、`False` なら `true` にする。
4. `SetParameter` より前に書いてある。または、そのノードの `parameters` で `False` を指定している。
   （`GroupAction` の中に書いた `SetParameter` が、グループの外に届いていない、も正解である。）
5. 時刻が 0 に戻ったのに、ノードは前の TF を溜めている。新しい TF が「古いもの」として捨てられている。
   TF を使うノードも起動し直す。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす `clock_check` を書き、コンテナの一時的なワークスペースで確認した（rclpy 7.1.12、tf2_ros_py 0.36.22、ros_gz_bridge 1.0.24、Gazebo Sim 8.15.0。コードは載せない方針のため省略）。Step 1・2・5.3 は Gazebo なしで、Step 3・4・6 は P19 と同じトピック名・フレーム名の簡単なモデルで確かめたうえで、P19 の条件を満たすロボット・ワールド・launch（`gui:=false`）でも、`use_sim_time` の一括設定・一時停止・TF の成否を確認した。Step 7 は、P19 の条件を満たすロボットと launch で確認した。4.1 のボタンは、検証用の仮想画面で Gazebo の画面を出し、押して確認した。ブラウザ（noVNC）での見え方と、PyCharm での操作は未確認 |
