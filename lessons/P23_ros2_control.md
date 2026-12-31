# P23 ros2_control ★5

| 項目 | 内容 |
|---|---|
| ステージ | S4 シミュレーションと制御 |
| 難易度 / 目安 | ★5 / 8 時間 |
| 使うもの | P20 までの `sim_description` と `sim_gazebo`、追加する 3 つのパッケージ、エディタ、ブラウザ（noVNC） |
| 作るもの | `sim_control` パッケージ（コントローラの設定・ブリッジの設定・launch）と、ロボットに足す `<ros2_control>` タグ |
| 前提 | [P19](P19_gazebo_bridge.md) でロボットを操作できること、[P20](P20_sim_time.md) で `use_sim_time` を揃えてあること、[P17](P17_lifecycle_node.md) の状態の考え方 |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P23 |
| 対応する公式チュートリアル | 無い。[ros2_control の公式文書](https://control.ros.org/jazzy/)を参照する |

**目的:** 実機でもシミュレーションでも同じ設定で動く、標準的な制御の枠組みを使う。

> **この演習は後回しにしてよい。** P24〜P28 は、P19 の DiffDrive プラグインのまま進められる。
> 時間がかかりそうなら先に [P24](P24_slam.md) へ進み、後から戻る。

**ファイルは自分で書く。** 本書は、条件・使う部品の名前・段階的なヒントまでを示し、完成したものは載せない。

本書のコマンドの出力は、このプロジェクトのイメージに 3 つのパッケージを足した検証用のコンテナ
（gz_ros2_control 1.2.20、controller_manager 4.50.0、diff_drive_controller 4.42.1）で、画面を出さずに確かめた。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：パッケージを足す](#0-準備パッケージを足す)
1. [Step 1 枠組みを知る](#step-1-枠組みを知る)
2. [Step 2 ロボットに切り替えスイッチを付ける](#step-2-ロボットに切り替えスイッチを付ける)
3. [Step 3 コントローラの設定を書く](#step-3-コントローラの設定を書く)
4. [Step 4 launch を書いて動かす](#step-4-launch-を書いて動かす)
5. [Step 5 中を観察する](#step-5-中を観察する)
6. [Step 6 動かす：Twist と TwistStamped](#step-6-動かすtwist-と-twiststamped)
7. [Step 7 指令が途絶えたら止まる](#step-7-指令が途絶えたら止まる)
8. [Step 8 わざと間違える](#step-8-わざと間違える)
9. [到達確認](#到達確認)
10. [うまくいかないとき](#うまくいかないとき)
11. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：パッケージを足す

### 0.1 足りないものを確かめる

**コンテナ**の中で打つ。

```bash
ros2 pkg prefix gz_ros2_control
```

**期待される結果:** `Package not found`。ros2_control の一式は、このプロジェクトのイメージに入っていない。

### 0.2 Dockerfile に足す

コンテナの中で `apt install` しても使えるが、**コンテナを作り直すと消える**。残すには、イメージの設計図である
`docker-compose/Dockerfile` に書く。

| # | 条件 |
|:-:|---|
| 1 | 足すパッケージは `ros-jazzy-ros2-control`・`ros-jazzy-ros2-controllers`・`ros-jazzy-gz-ros2-control` の 3 つ |
| 2 | **新しい `RUN` として**、既存の `apt-get install` の並びの**いちばん後ろ**（`pip3 install ... debugpy` の前）に置く |
| 3 | 形は、すぐ上の `RUN` と同じにする（`apt-get update` から始め、最後に `rm -rf /var/lib/apt/lists/*`） |

条件 2 の理由は、**Docker は、変わった行より後ろだけを作り直す**からである。既存の `RUN` に書き足すと、
その行から後ろのパッケージがすべて入れ直しになる。時間がかかり、版も新しくなる。

### 0.3 作り直す

**Mac** で、順に打つ。コンテナで動かしているものは、先に `Ctrl+C` で止めておく。

```bash
docker compose -f docker-compose/docker-compose.yml build
```

```bash
./scripts/down.sh
```

```bash
./scripts/up.sh
```

自分のパッケージ（`ros2_ws/`）とビルド成果物は残る。前に作ったときのキャッシュが残っていなければ、
条件 2 を守っても、すべての入れ直し（20〜40 分）になる。

コンテナに入り直し、もう一度 `ros2 pkg prefix gz_ros2_control` を打つ。**期待される結果:** `/opt/ros/jazzy`。

### 0.4 ターミナル

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | Gazebo の画面を見る |
| **エディタ** | Mac で PyCharm | ファイルを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | launch を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | teleop を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 確認のコマンド |

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

---

## Step 1 枠組みを知る

P19 では、Gazebo の DiffDrive プラグインが「`/cmd_vel` を受け取る・車輪の速さに直す・車輪を回す・`/odom` を計算する」を
1 つで行っていた。手軽だが、**Gazebo の中でしか使えない**。実機のモーターは回せない。

ros2_control は、これを 2 つに分ける。

```mermaid
flowchart TB
    CMD["/cmd_vel（TwistStamped）"] --> DDC
    subgraph CM["controller_manager"]
        DDC["diff_drive_controller<br/>速度を車輪の速さに直す"]
        JSB["joint_state_broadcaster<br/>関節の状態を配る"]
        HW["ハードウェアインターフェース<br/>gz_ros2_control/GazeboSimSystem"]
    end
    DDC -->|"車輪の速さ（command）"| HW
    HW -->|"車輪の角度・速さ（state）"| DDC
    HW -->|"state"| JSB
    HW <--> WH["Gazebo の車輪"]
    DDC --> ODOM["/odom・/tf"]
    JSB --> JS["/joint_states"]
classDef default fill:#000,stroke:#fff,color:#fff
class CMD,DDC,JSB,HW,WH,ODOM,JS default
style CM fill:#1a1a1a,stroke:#fff,color:#fff
```

| 言葉 | 意味 | 書く場所 |
|---|---|---|
| **コントローラ** | 計算をする部品。相手が Gazebo か実機かを知らない | YAML（Step 3） |
| **ハードウェアインターフェース** | 実際の関節との窓口。**実機に移るときは、ここだけを取り替える** | URDF（Step 2） |
| **`controller_manager`** | 両方を持ち、決まった周期で「読む → 計算 → 書く」を繰り返す | 起動は Gazebo のプラグインが行う |
| **spawner** | 「このコントローラを読み込んで動かして」と頼む、使い切りのコマンド | launch（Step 4） |

P19 のブリッジとの違いも大事である。`/odom`・`/tf`・`/joint_states`・`/cmd_vel` は、
Gazebo の中で動く**ROS 2 のノード**が直接扱う。**この 4 本に橋は要らない。**

---

## Step 2 ロボットに切り替えスイッチを付ける

P24 以降は DiffDrive のまま使うので、**既定では今までと同じ、頼んだときだけ ros2_control** にする。

### 2.1 条件

`sim_description/urdf/sim_robot.gazebo.xacro` を直し、新しく `sim_robot.ros2_control.xacro` を作る。

| # | ファイル | 条件 |
|:-:|---|---|
| 1 | `sim_robot.gazebo.xacro` | xacro の引数 `use_ros2_control` を宣言する。既定は `false` |
| 2 | 同上 | `false` のときだけ、DiffDrive と JointStatePublisher の `<gazebo>` を入れる |
| 3 | 同上 | `true` のときだけ、`sim_robot.ros2_control.xacro` を取り込む |
| 4 | 同上 | センサと、キャスタの摩擦は、どちらでも入れる |
| 5 | `sim_robot.ros2_control.xacro` | `<ros2_control>` タグを 1 つ置く（下の表） |
| 6 | 同上 | `controller_manager` を起動する Gazebo のプラグインを `<gazebo>` に置く（下の表） |

**`<ros2_control>` に書くもの**（`<robot>` のすぐ下。`name` は自由、`type` は `system`）

| 項目 | 値 |
|---|---|
| `<hardware>` の中の `<plugin>` | `gz_ros2_control/GazeboSimSystem` |
| 左右の車輪の関節ごとに `<joint name="…">` | P16 の関節の名前 |
| それぞれの `<command_interface name="…"/>` | `velocity`（速さを指令する） |
| それぞれの `<state_interface name="…"/>` | `position` と `velocity` の 2 つ |

**Gazebo のプラグイン**

| 項目 | 値 |
|---|---|
| `filename` / `name` | `gz_ros2_control-system` / `gz_ros2_control::GazeboSimROS2ControlPlugin` |
| `<parameters>` | Step 3 の `controllers.yaml` のパス（`$(find sim_control)` から書く） |

`plugin` という言葉が 2 回出るが、別物である。1 つ目は**関節との窓口**、2 つ目は**`controller_manager` を動かす土台**になる。

<details>
<summary>ヒント 1：切り替えに使うタグ</summary>

`<xacro:arg name="…" default="…"/>` で宣言し、`$(arg …)` で読む。
囲むのは `<xacro:if value="…">` と `<xacro:unless value="…">` の組である。`include` も `if` の中に書ける。

</details>

<details>
<summary>ヒント 2：ファイルの骨組み</summary>

```
robot（name なし）
├── ros2_control（name と type）
│   ├── hardware
│   │   └── plugin
│   ├── joint（左）→ command_interface × 1、state_interface × 2
│   └── joint（右）→ 同じ
└── gazebo
    └── plugin（filename と name）
        └── parameters
```

</details>

### 2.2 確かめる

`$(find sim_control)` は、パッケージが無いと失敗する。先に Step 3.1 のパッケージの枠だけを作り、ビルドしておく。
**ターミナル C** で、2 通りに展開して見比べる。

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro | grep -e "systems::DiffDrive" -e "<ros2_control"
```

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro use_ros2_control:=true | grep -e "systems::DiffDrive" -e "<ros2_control"
```

**期待される結果:** 1 つ目に出るのは DiffDrive の行だけ、2 つ目に出るのは `<ros2_control` の行だけである。

> ⚠️ **両方を同時に入れない。** 1 組の車輪を 2 つの部品が取り合う。

---

## Step 3 コントローラの設定を書く

### 3.1 パッケージを作る

`src/` に **`sim_control`**（ament_python）を作る。

| # | 条件 |
|:-:|---|
| 1 | `config/` と `launch/` を持ち、`data_files` で `share/sim_control/` の下に置かれるようにする |
| 2 | `package.xml` に `sim_description`・`sim_gazebo`・`gz_ros2_control`・`controller_manager`・`diff_drive_controller`・`joint_state_broadcaster` を `exec_depend` で書く |

### 3.2 `config/controllers.yaml` の条件

P09 と同じ、**ノード名の下に `ros__parameters:`** の形のパラメータファイルである。ノードは 2 つ書く。

**`controller_manager`**

| 項目 | 値 |
|---|---|
| `update_rate` | 100（1 秒に 100 回、読む → 計算 → 書く） |
| `joint_state_broadcaster` の下の `type` | `joint_state_broadcaster/JointStateBroadcaster` |
| `diff_drive_controller` の下の `type` | `diff_drive_controller/DiffDriveController` |

ここで決めるのは「**この名前を頼まれたら、この種類の部品を使う**」という対応である。

**`diff_drive_controller`**

| 項目 | 値 | P19 の DiffDrive で対応するもの |
|---|---|---|
| `left_wheel_names` / `right_wheel_names` | 関節の名前の**リスト** | `left_joint` / `right_joint` |
| `wheel_separation` / `wheel_radius` | 0.23 / 0.05 | 同じ |
| `odom_frame_id` / `base_frame_id` | `odom` / `base_footprint` | `frame_id` / `child_frame_id` |
| `enable_odom_tf` | `true` | `tf_topic` |
| `cmd_vel_timeout` | 0.5 | **無い**（Step 7） |

`joint_state_broadcaster` には、設定が要らない。

<details>
<summary>ヒント：書いた後に疑う所</summary>

`left_wheel_names` は、1 つだけでも `["…"]` の形にする。1 輪に 2 つ以上のタイヤを持つロボットのためである。
字下げは、`controller_manager:` と `diff_drive_controller:`（2 つ目のほう）が**同じ深さ**（左端）になる。

</details>

### 3.3 `config/bridge.yaml` の条件

P19・P20 の `bridge.yaml` を写し、**橋を 4 本だけ残す**：`/scan`・`/camera/image_raw`・`/camera/camera_info`・`/clock`。
`/cmd_vel`・`/odom`・`/tf`・`/joint_states` は消す。残すと何が起きるかは Step 8 で見る。

---

## Step 4 launch を書いて動かす

### 4.1 条件

`launch/sim_control.launch.py` を書く。P20 で直した `sim.launch.py` を写して始めると早い。

| # | 条件 |
|:-:|---|
| 1 | 引数 `world`・`gui`・`use_sim_time` と、Gazebo・`robot_state_publisher`・`create` は `sim.launch.py` と同じ |
| 2 | ワールドは、これまでどおり `sim_gazebo` のものを使う |
| 3 | xacro に `use_ros2_control:=true` を渡す |
| 4 | ブリッジには、`sim_control` の `bridge.yaml` を渡す |
| 5 | `controller_manager` パッケージの `spawner` を 2 つ起動する。頼むのは `joint_state_broadcaster` と `diff_drive_controller` |
| 6 | `diff_drive_controller` のトピックを、これまでと同じ `/cmd_vel` と `/odom` にする |

条件 6 が要るのは、このコントローラが、自分の名前を付けた `/diff_drive_controller/cmd_vel` と
`/diff_drive_controller/odom` を使うからである。`/tf` は、はじめからそのままの名前で出る。

ところが、**launch の `remappings` は効かない。** `spawner` は頼むだけの別のプロセスで、
コントローラは Gazebo の中の `controller_manager` が動かすからである。
そこで、`spawner` の引数 `--controller-ros-args` で「動かすときに、この付け替えをして」と伝える。

<details>
<summary>ヒント 1：xacro への渡し方</summary>

`Command([...])` は、中身をつないで 1 つのコマンドにする。最後に ` use_ros2_control:=true` を足す。
**先頭の空白を忘れない**（P19 の `-r ` と同じ）。

</details>

<details>
<summary>ヒント 2：--controller-ros-args の値</summary>

P11 で手で打った `-r 元の名前:=新しい名前` を、2 つ分つないだ**1 つの文字列**である。
`arguments` のリストでは、コントローラ名・`--controller-ros-args`・その文字列の 3 要素になる。

</details>

### 4.2 動かす

**ターミナル A** でビルドして動かす。

```bash
colcon build --symlink-install --packages-select sim_description sim_control
```

```bash
source install/setup.bash
```

```bash
ros2 launch sim_control sim_control.launch.py
```

**期待される結果（ターミナル A、主要な行）**

```
[gazebo-1] [INFO] [...] [gz_ros_control]: Loading controller_manager
[gazebo-1] [INFO] [...] [controller_manager]: Received robot description from topic.
[gazebo-1] [INFO] [...] [gz_ros_control]: Loading joint: left_wheel_joint
[gazebo-1] [INFO] [...] [gz_ros_control]: Loading joint: right_wheel_joint
[spawner-5] [INFO] [...] [spawner_joint_state_broadcaster]: Configured and activated joint_state_broadcaster
[spawner-6] [INFO] [...] [spawner_diff_drive_controller]: Configured and activated diff_drive_controller
[INFO] [spawner-6]: process has finished cleanly [pid ...]
```

- `controller_manager` の行に `[gazebo-1]` と付く。**Gazebo のプロセスの中で動いている**証拠である
- `spawner` は、頼み終えたら終わるのが正しい（`create` と同じ）
- 起動の途中に `waiting for service /controller_manager/list_controllers` と出るのも正しい。
  `controller_manager` は、ロボットが置かれてから起動する。**`spawner` は、それを自分で待つ**
- 2 つの `spawner` を同時に起動しても、1 つずつ順番に処理される

その後、次の警告が **1 秒ごとに出続ける**。止まっているロボットに指令が来ていないという知らせで、異常ではない（Step 7）。

```
[gazebo-1] [WARN] [...] [diff_drive_controller]: Velocity command timed out. Braking.
```

---

## Step 5 中を観察する

**ターミナル C** で順に打つ。

```bash
ros2 control list_controllers
```

**期待される結果（並び順は変わる）:** 2 つとも `active`。`inactive` や `unconfigured` なら、まだ動いていない。
P17 のライフサイクルと同じ状態である。

```
joint_state_broadcaster joint_state_broadcaster/JointStateBroadcaster  active
diff_drive_controller   diff_drive_controller/DiffDriveController      active
```

```bash
ros2 control list_hardware_interfaces
```

**期待される結果（車輪の部分）**

```
command interfaces
	left_wheel_joint/velocity [available] [claimed]
	right_wheel_joint/velocity [available] [claimed]
state interfaces
	left_wheel_joint/position
	left_wheel_joint/velocity
	right_wheel_joint/position
	right_wheel_joint/velocity
```

URDF に書いた窓口が、そのまま並ぶ。**`[claimed]`** は「どれかのコントローラが握っている」の意味で、
**指令の窓口を握れるのは 1 つだけ**である。読むだけの `state` は、いくつでも同時に使える。

```bash
gz topic -l
```

**期待される結果:** `/scan` や `/clock` はあるが、`/cmd_vel`・`/odom`・`/tf`・`/joint_states` は**無い**。
P19 と違い、これらは Gazebo のトピックではなくなった。

```bash
ros2 topic info /cmd_vel
```

**期待される結果:** 型が `geometry_msgs/msg/TwistStamped`、`Subscription count: 1`。**P19 と型が違う。**

---

## Step 6 動かす：Twist と TwistStamped

### 6.1 いつもの teleop で動かしてみる

**ターミナル B** で、P19 と同じように起動し、`i` を押す。

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

**期待される結果:** **動かない。** teleop にも launch にも、エラーは何も出ない。

**ターミナル C** で、teleop を動かしたまま調べる。

```bash
ros2 topic info -v /cmd_vel
```

**期待される結果（主要な行）**

```
Type: ['geometry_msgs/msg/Twist', 'geometry_msgs/msg/TwistStamped']

Publisher count: 1
Node name: teleop_twist_keyboard
Topic type: geometry_msgs/msg/Twist

Subscription count: 1
Node name: diff_drive_controller
Topic type: geometry_msgs/msg/TwistStamped
```

`Type:` に**型が 2 つ**並んでいる。送り手も受け手も 1 つずつ数えられているのに、間は繋がっていない。
`ros2 topic echo /cmd_vel` も、`Cannot echo topic '/cmd_vel', as it contains more than one type` と言って断る。

**名前が同じでも、型が違うトピックは繋がらない。** `TwistStamped` は、`Twist` に「いつの指令か」（`header`）を足した型である。
Jazzy の `diff_drive_controller` は、こちらしか受けない。

teleop を `Ctrl+C` で止める。

### 6.2 TwistStamped を出す

teleop には、型を切り替えるパラメータがある。

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true -p frame_id:=base_footprint -p use_sim_time:=true
```

| パラメータ | 意味 |
|---|---|
| `stamped` | `TwistStamped` で出す |
| `frame_id` | 指令がどの座標系で見たものか。`stamped` が `true` のときだけ指定できる |
| `use_sim_time` | 時刻を Gazebo の時計で付ける。**省くと危ない**（Step 7.2） |

速さを `z` で 0.2 くらいまで落としてから、`i` を**押し続ける**。

**期待される結果（ブラウザ）:** 押している間だけ前に進み、放すとすぐ止まる。`k` を押さなくても止まる。

> 自作のノード（P21 の `obstacle_avoider` など）は `Twist` を出すので、このままでは動かない。
> 動かすには、`TwistStamped` に直し、`header.stamp` に `self.get_clock().now().to_msg()` を入れる。

### 6.3 `/odom` を確かめる

動かした後、**ターミナル C** で 2 つを比べる（P19 の Step 5.5 と同じ）。

```bash
ros2 run tf2_ros tf2_echo odom base_footprint
```

```bash
gz model -m sim_robot -p
```

**期待される結果:** ほぼ一致する（確認時、約 2.4 rad 回ってから 0.6 m 進み、位置の差は 3 mm、向きの差は 0.005 rad）。

---

## Step 7 指令が途絶えたら止まる

### 7.1 1 回だけ送る

**ターミナル C** で、1 回だけ送る。

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/TwistStamped "{twist: {linear: {x: 0.2}}}"
```

**期待される結果:** **約 0.1 m だけ進んで止まる。** 0.2 m/s × 0.5 秒（`cmd_vel_timeout`）である。

| | 指令を 1 回だけ送ると |
|---|---|
| turtlesim（P01） | 約 1 秒で止まる |
| DiffDrive プラグイン（P19） | 走り続ける |
| `diff_drive_controller` | `cmd_vel_timeout` で止まる |

実機では、通信が切れたときに走り続けるのがいちばん危ない。**途絶えたら止まる**のが、制御では普通の作りである。
`cmd_vel_timeout` を `0.0` にすると、この働きは無くなる。

ターミナル A には、1 度だけ次の警告も出る。`ros2 topic pub` で時刻を書かなかったので、届いた時刻で代用したという意味である。

```
Received TwistStamped with zero timestamp, setting it to current time, this message will only be shown once
```

### 7.2 時計を間違えると、止まらない

どれだけ古い指令かは、**指令に書かれた時刻と、シミュレーションの時計の差**で決まる。
では、teleop から `use_sim_time` を外すとどうなるか。**広い場所で**（`empty` のワールドで）試す。

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p stamped:=true -p frame_id:=base_footprint
```

`i` を **1 回だけ**押して、放す。

**期待される結果:** **止まらずに走り続ける。** ターミナル A の `Braking` の警告も止まる。`k` を押すか、teleop を終えると止まる
（teleop は、終わるときに速度 0 を送る）。

実時間の時刻は「2027 年」、シミュレーションの時計は「数十秒」なので、コントローラには
**はるか未来の指令**に見える。いつまで経っても、古くならない。

逆に、時刻が 0.5 秒より古い指令は、受け取った時点で捨てられ、次の警告が出る。

```
Ignoring the received message (timestamp 1.0000000000) because it is older than the current time by 17.3540000000 seconds, which exceeds the allowed timeout (0.5000)
```

**安全のための仕組みは、時計が揃って初めて働く。** P20 の話が、ここで効いてくる。

---

## Step 8 わざと間違える

1 つずつ起こし、直してから次へ進む。直したら launch を `Ctrl+C` で止めて起動し直す。

### 8.1 コントローラを止める

壊さずに、動かしたまま試せる。**ターミナル C** で打つ。

```bash
ros2 control set_controller_state diff_drive_controller inactive
```

**期待される結果:** `Successfully deactivated diff_drive_controller`。teleop（6.2 のもの）で指令を送っても動かず、
ターミナル A に `Can't accept new commands. subscriber is inactive` と出る。`/odom` も止まる。

```bash
ros2 control set_controller_state diff_drive_controller active
```

**期待される結果:** また動く。

### 8.2 関節の名前を間違える

`controllers.yaml` の `left_wheel_names` を `left_wheel` に変えて起動する。

**期待される結果（ターミナル A）**

```
[gazebo-1] [WARN] [...] [controller_manager]: Unable to activate controller 'diff_drive_controller' since the command interface 'left_wheel/velocity' is not available.
[spawner-6] [ERROR] [...] [spawner_diff_drive_controller]: Failed to activate controller : diff_drive_controller
[ERROR] [spawner-6]: process has died [pid ..., exit code 1, ...]
```

`ros2 control list_controllers` では `inactive` になる。読み込みと設定はできたが、握ろうとした窓口が無い。
**Gazebo もほかのノードも動き続ける**ので、画面だけを見ていると気付かない。

### 8.3 xacro の引数を忘れる

launch の ` use_ros2_control:=true` を消して起動する。

**期待される結果（ターミナル A）:** ロボットは出るが、次の警告が約 10 秒ごとに繰り返される。

```
[spawner-5] [WARN] [...] [spawner_joint_state_broadcaster]: Could not contact service /controller_manager/list_controllers
```

プラグインがロボットに付いていないので、`controller_manager` がどこにも居ない。
もう片方の `spawner` は、順番を待ったまま `Failed to acquire lock in 20 seconds` と出す。**原因は 1 つ目のほうにある。**

### 8.4 橋を残したままにする

launch のブリッジに、`sim_control` ではなく `sim_gazebo` の `bridge.yaml` を渡して起動する。
**ターミナル B** で、**`stamped` を付けない**いつもの teleop を動かし、`i` を押す。

**期待される結果（ターミナル A）:** 次の行が出るのに、ロボットは動かない。

```
[parameter_bridge-4] [INFO] [...] [ros_gz_bridge]: Passing message from ROS geometry_msgs/msg/Twist to Gazebo gz.msgs.Twist (showing msg only once per type)
```

橋は `Twist` を受け取り、Gazebo へ渡している。しかし、向こう岸で受け取る DiffDrive は、もう居ない。
**「渡した」というログは、「動いた」という証拠ではない。** 要らなくなった橋は消しておく。

---

## 到達確認

次の 5 問に答えられ、DiffDrive プラグインを外したロボットを `diff_drive_controller` 経由で P19 と同じように操作できれば、
P23 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. このロボットを実機に移すとき、取り替えるのは次のどれか。`controllers.yaml` の `diff_drive_controller`／URDF の `<hardware>` の `<plugin>`／teleop。
2. `controller_manager` を起動しているのは誰か。`spawner` の役割は何か。
3. teleop のキーを押しても動かず、エラーも出ない。まず打つコマンドと、見る所を答えよ。
4. 指令を 1 回だけ送った。P19 のロボットと、このロボットで、その後の動きはどう違うか。
5. `stamped:=true` にした teleop で、キーを放しても止まらない。何が抜けているか。なぜ止まらないのか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Package not found`（作り直したのに） | 古いイメージのまま動いている | `build` の後に `down.sh` と `up.sh` をしたか確かめる（Step 0.3） |
| `The 'type' param was not defined for 'diff_drive_controller'` | `controller_manager` の下の名前と、`spawner` に頼んだ名前が違う | 2 か所と、launch の名前を同じにする |
| `Unable to activate controller ... is not available` | 関節の名前か、`<command_interface>` が違う | `ros2 control list_hardware_interfaces` の名前と比べる（Step 8.2） |
| `Could not contact service /controller_manager/list_controllers` が続く | プラグインがロボットに付いていない | xacro の引数を確かめる（Step 8.3） |
| キーを押しても動かない。エラーも無い | `Twist` を出している | `ros2 topic info -v /cmd_vel` で型を見る（Step 6） |
| キーを放しても止まらない | 指令の時刻が実時間になっている | teleop に `use_sim_time:=true` を付ける（Step 7.2） |
| キーを押し続けても、少し進んでは止まる | 画面や通信が重く、0.5 秒以内に次の指令が届いていない | `gui:=false` にする |
| `Velocity command timed out. Braking.` が出続ける | 指令が来ていないだけ（正常） | 何もしない |
| `/diff_drive_controller/cmd_vel` があり、`/cmd_vel` が無い | 付け替えが届いていない | `--controller-ros-args` を見直す（Step 4.1） |
| P24 以降の演習で車輪が動かない | `use_ros2_control` の既定が `true` のまま | 既定を `false` に戻し、`sim.launch.py` で起動する |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) の 6 章を参照する。

> **Nav2（P25）と組み合わせるとき:** Nav2 も、既定では `Twist` を出す。パラメータ `enable_stamped_cmd_vel` を
> `true` にしないと、ここと同じく黙って動かない。

---

## 到達確認の答え

1. URDF の `<hardware>` の `<plugin>`。Gazebo 用の窓口を、実機のモーター用の窓口に替える。コントローラも teleop もそのままである。
2. Gazebo のプラグイン（`gz_ros2_control-system`）が、Gazebo のプロセスの中で起動する。`spawner` は、
   その `controller_manager` に「読み込んで動かして」と頼んで終わる。自分でコントローラを動かしてはいない。
3. `ros2 topic info -v /cmd_vel`。送り手と受け手の `Topic type` が同じかを見る。片方が `Twist`、もう片方が `TwistStamped` なら繋がらない。
4. P19 のロボットは走り続ける。このロボットは `cmd_vel_timeout`（0.5 秒）で止まる。
5. `use_sim_time:=true`。指令に実時間の時刻が付き、シミュレーションの時計から見ると未来の指令になる。古くならないので、時間切れが起きない。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たすパッケージを、このプロジェクトのイメージに 3 つのパッケージを足した検証用のコンテナで動かして確認した（gz_ros2_control 1.2.20、controller_manager 4.50.0、diff_drive_controller 4.42.1、teleop_twist_keyboard 2.4.1、Gazebo Sim 8.15.0。ワールドは `empty`、`gui:=false`）。Step 2・4〜8 のコマンドの出力・警告・エラー文と、走った距離、`/odom` と本当の位置の差は実測。teleop は、疑似端末にキーを送って確かめた。時刻が古い指令・未来の指令の扱いは、動作と diff_drive_controller 4.42.1 のソースの両方で確認。コードは載せない方針のため省略。**Step 0 のうち、Dockerfile の編集とイメージの作り直しは未確認**（動いているコンテナに同じ 3 つを `apt-get install` で足し、既存のパッケージの版が上がらないことは確認。ダウンロードは約 5 MB だった）。ブラウザ（noVNC）での見え方と、PyCharm での操作も未確認 |
