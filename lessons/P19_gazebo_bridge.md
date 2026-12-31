# P19 Gazebo とブリッジ ★4

| 項目 | 内容 |
|---|---|
| ステージ | S4 シミュレーションと制御 |
| 難易度 / 目安 | ★4 / 6 時間 |
| 使うもの | Gazebo Harmonic、P16 の `sim_description`、エディタ、ブラウザ（noVNC） |
| 作るもの | `sim_gazebo` パッケージ（ワールド 3 つ・ブリッジの設定・launch）と、P16 のロボットに足すプラグイン |
| 前提 | [P16](P16_urdf_xacro_rviz.md) のロボットが RViz2 に表示されること。[P14](P14_launch.md) の launch が書けること |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P19 |
| 対応する公式チュートリアル | Advanced「Simulators → Gazebo」、Intermediate「Using a URDF in Gazebo」（どちらも旧世代の書き方が混じる） |

**目的:** P16 で作ったロボットを、重さや摩擦のある世界（物理シミュレーション）に置き、ROS 2 から操作する。
ここから先の演習は、すべてこのロボットを使う。

**ファイルは自分で書く。** 本書は、満たすべき条件・使う部品の名前・段階的なヒントまでを示す。
ワールドも、プラグインも、launch も、完成したものは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（Gazebo Sim 8.15.0、ros_gz 1.0.24）で、
P16 と同じ寸法のロボットを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：2 つの世界と、ターミナル](#0-準備2-つの世界とターミナル)
1. [Step 1 空のワールドを作って動かす](#step-1-空のワールドを作って動かす)
2. [Step 2 ロボットに動く仕組みとセンサを足す](#step-2-ロボットに動く仕組みとセンサを足す)
3. [Step 3 ロボットを置いて、Gazebo だけで動かす](#step-3-ロボットを置いてgazebo-だけで動かす)
4. [Step 4 ROS 2 との橋を架ける](#step-4-ros-2-との橋を架ける)
5. [Step 5 launch にまとめて、キーボードで操作する](#step-5-launch-にまとめてキーボードで操作する)
6. [Step 6 わざと間違える](#step-6-わざと間違える)
7. [Step 7 部屋と迷路を作る](#step-7-部屋と迷路を作る)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：2 つの世界と、ターミナル

### 0.1 Gazebo は ROS 2 とは別の世界である

Gazebo は、ROS 2 が無くても動く独立したソフトウェアで、**自分専用のトピックを持っている**。
名前が同じ `/scan` でも、Gazebo の `/scan` と ROS 2 の `/scan` は別物で、放っておいても繋がらない。
その間に立って、メッセージを詰め替えるのが **`ros_gz_bridge`** である。

```mermaid
flowchart LR
    subgraph ROS["ROS 2 の世界（ros2 topic）"]
        T["teleop_twist_keyboard"]
        U["自分のノード"]
    end
    B["ros_gz_bridge"]
    subgraph GZ["Gazebo の世界（gz topic）"]
        D["DiffDrive（車輪を回す）"]
        S["LiDAR・カメラ"]
    end
    T -->|"/cmd_vel"| B
    B -->|"/cmd_vel"| D
    D -->|"/odom"| B
    S -->|"/scan"| B
    B -->|"/odom・/scan"| U
classDef default fill:#000,stroke:#fff,color:#fff
class T,U,B,D,S default
style ROS fill:#1a1a1a,stroke:#fff,color:#fff
style GZ fill:#1a1a1a,stroke:#fff,color:#fff
```

この図のどこで止まっているかを、**`gz topic` と `ros2 topic` を打ち比べて**切り分けるのが、この演習の中心である。

### 0.2 ターミナル

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | Gazebo の画面を見る |
| **エディタ** | Mac で PyCharm | ファイルを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | Gazebo（Step 5 からは launch）を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | ブリッジ（Step 5 からは teleop）を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

### 0.3 版を確かめる

**ターミナル C** で実行する。

```bash
gz sim --versions
```

**期待される結果:** `8.` で始まる番号（確認時は `8.15.0`）。8 系が **Harmonic** である。

```bash
ign gazebo
```

**期待される結果:** `ign: command not found`。`ign` は前の世代のコマンドで、この環境には無い。
**記事に `ign` や `ignition` が出てきたら、`gz` に読み替える**
（[Humble と Jazzy の違い](../docs/humble_jazzy_diff.md) 4 章）。

---

## Step 1 空のワールドを作って動かす

### 1.1 パッケージを作る

P16 の `sim_description` と同じ要領で、`src/` に **`sim_gazebo`**（ament_python）を作る。

| # | 条件 |
|:-:|---|
| 1 | `worlds/`・`config/`・`launch/` の 3 つのフォルダを持つ |
| 2 | `setup.py` の `data_files` で、3 つとも `share/sim_gazebo/` の下に置かれるようにする |
| 3 | `package.xml` に、実行時に使う `sim_description`・`robot_state_publisher`・`ros_gz_sim`・`ros_gz_bridge`・`xacro` を `exec_depend` で書く |

### 1.2 ワールドの条件

**ワールド**は、地面・光・置物と、「この世界で何を計算するか」を書いたファイルである。
形式は URDF ではなく **SDF** という XML を使う。`worlds/empty.sdf` を作る。

| # | 条件 |
|:-:|---|
| 1 | `<sdf version="1.10">` の中に `<world name="empty">` を 1 つ置く |
| 2 | 下の 4 つの**システム**を読み込む |
| 3 | 物理計算の 1 歩を 0.001 秒、目標の速さを実時間の 1.0 倍にする（`<physics>` の `max_step_size` と `real_time_factor`） |
| 4 | 動かない地面（`<static>true</static>` のモデル。形は `<plane>`）と、上から照らす光（`<light type="directional">`）を置く |

| システム | `filename` | `name` | 無いとどうなるか |
|---|---|---|---|
| 物理 | `gz-sim-physics-system` | `gz::sim::systems::Physics` | 物が落ちない（浮いたまま止まる） |
| 利用者の指示 | `gz-sim-user-commands-system` | `gz::sim::systems::UserCommands` | 後からロボットを置けない（`Entity creation was interrupted`） |
| 画面への送信 | `gz-sim-scene-broadcaster-system` | `gz::sim::systems::SceneBroadcaster` | 画面やコマンドに、モデルの情報が届かない |
| センサ | `gz-sim-sensors-system` | `gz::sim::systems::Sensors` | LiDAR とカメラが働かない（Step 6 で体験する） |

システムは `<plugin filename="…" name="…"/>` の形で書く。センサだけは、中に
`<render_engine>ogre2</render_engine>` を入れる。

<details>
<summary>ヒント 1：全体の骨組み</summary>

```
sdf
└── world（name）
    ├── physics（name と type が要る。type は "ignored" でよい）
    ├── plugin × 4
    ├── light（pose・direction・diffuse）
    └── model（ground_plane。static）
        └── link
            ├── collision → geometry → plane   … ぶつかる形
            └── visual    → geometry → plane   … 見える形
```

URDF と同じく、**見える形とぶつかる形は別に書く**。

</details>

<details>
<summary>ヒント 2：実物を読む</summary>

Gazebo に付いている見本が、いちばん確かな教材である。**ターミナル C** で読める。

```bash
less /opt/ros/jazzy/opt/gz_sim_vendor/share/gz/gz-sim8/worlds/gpu_lidar_sensor.sdf
```

先頭のあたりに、`physics`・`plugin`・`light`・`ground_plane` が並んでいる。

</details>

### 1.3 動かす

**ターミナル A** で、自分のファイルを**パス付き**で指定する。

```bash
gz sim -r src/sim_gazebo/worlds/empty.sdf
```

**期待される結果（ブラウザ）:** 灰色の地面と格子のある 3D 画面が開く。右側の「Entity Tree」に `ground_plane` がある。

> ⚠️ **`gz sim empty.sdf` のようにファイル名だけで打たない。** Gazebo には、同じ `empty.sdf` という名前の
> 見本が付いている。今いる場所に無い名前だけを渡すと、**自分のファイルではなく見本のほうが開く**。

**ターミナル C** で、Gazebo 側のトピックを見る。

```bash
gz topic -l
```

**期待される結果（主要な行）:** ワールドの名前 `empty` が入ったトピックが並ぶ。

```
/clock
/stats
/world/empty/clock
/world/empty/stats
```

```bash
ros2 topic list
```

**期待される結果:** `/parameter_events` と `/rosout` だけである。**ROS 2 からは、Gazebo がまったく見えていない。**

### 1.4 `gz sim` の起動のしかた

| 書き方 | 意味 |
|---|---|
| `-r` | 起動したらすぐ時間を進める。**付けないと一時停止のまま**始まる |
| `-s` | 画面を出さず、計算だけを行う（ヘッドレス） |
| `-v 4` | 詳しいログを出す。原因を調べるときに使う |

**ターミナル A** を `Ctrl+C` で止める。

---

## Step 2 ロボットに動く仕組みとセンサを足す

P16 のロボットは、形と重さだけを持っている。**Gazebo に「この関節をモーターで回す」「ここに LiDAR がある」と
教えるもの**が、まだ無い。それを、URDF の中の `<gazebo>` タグに書く。RViz2 は、このタグを読み飛ばす。

### 2.1 条件

`sim_description/urdf/` に **`sim_robot.gazebo.xacro`** を作り、`sim_robot.urdf.xacro` から `xacro:include` で取り込む。
ファイルを分けるのは、「形」と「シミュレータ用の設定」を混ぜないためである（P23 では、この中身だけを差し替える）。

**ロボット全体に付けるもの**（`<gazebo>`。`reference` なし）

| # | 部品 | `filename` / `name` | 設定する項目 |
|:-:|---|---|---|
| 1 | 差動二輪の駆動 | `gz-sim-diff-drive-system` / `gz::sim::systems::DiffDrive` | 下の表 |
| 2 | 関節の角度の送信 | `gz-sim-joint-state-publisher-system` / `gz::sim::systems::JointStatePublisher` | `topic` を `joint_states` |

| DiffDrive の項目 | 値 | 意味 |
|---|---|---|
| `left_joint` / `right_joint` | P16 の関節の名前 | どの関節を回すか |
| `wheel_separation` / `wheel_radius` | 0.23 / 0.05 | P16 の寸法。**違うと、曲がる角度や進む距離の計算がずれる** |
| `topic` | `cmd_vel` | 速度の指令を受け取る |
| `odom_topic` / `tf_topic` | `odom` / `tf` | 車輪の回転から計算した位置を送る |
| `frame_id` / `child_frame_id` | `odom` / `base_footprint` | どの座標系から見た、どこの位置か |

**リンクに付けるもの**（`<gazebo reference="リンク名">`）

| # | リンク | 部品 | 条件 |
|:-:|---|---|---|
| 3 | `lidar_link` | `<sensor type="gpu_lidar">` | `topic` は `scan`、毎秒 10 回、水平に 1 周（−π〜π）を 360 本、0.12〜10 m |
| 4 | `camera_link` | `<sensor type="camera">` | `topic` は `camera/image_raw`、毎秒 10 回、320×240、`<camera>` の中の `camera_info_topic` は `camera/camera_info` |
| 5 | 両方のセンサ | `<gz_frame_id>` | 付けたリンクの名前。理由は Step 6 で確かめる |
| 6 | `caster_link` | `<mu1>` と `<mu2>` | 0.01（ほとんど滑る） |

条件 6 は、キャスタが回らない固定の部品だからである。摩擦が大きいと、引きずって曲がりにくくなる。

> 💡 画素数と回数を小さめにしているのは、センサの絵もすべて CPU で描くためである
> （[セットアップガイド 5.3](../docs/setup_guide.md#53-m2-での描画性能とリアルタイムファクタ)）。

<details>
<summary>ヒント 1：センサの骨組み</summary>

LiDAR も同じ形で、`camera` の代わりに `lidar` を書く。

```
gazebo（reference）
└── sensor（name と type）
    ├── topic
    ├── update_rate
    ├── gz_frame_id
    └── camera
        ├── camera_info_topic
        ├── horizontal_fov      … 見える幅（ラジアン）
        ├── image → width / height
        └── clip  → near / far  … 映る距離の範囲
```

</details>

<details>
<summary>ヒント 2：LiDAR の中身</summary>

`lidar` の下は、`scan → horizontal`（`samples`・`min_angle`・`max_angle`）と、`range`（`min`・`max`）の 2 つに分かれる。
Step 1 で読んだ見本 `gpu_lidar_sensor.sdf` にも、同じ並びがある。

</details>

<details>
<summary>ヒント 3：取り込む側</summary>

取り込まれるファイルも、`<robot>` で始まる xacro である。ただし `name` は要らない。
場所は `$(find sim_description)` から書くと、どこで実行しても見つかる。

</details>

### 2.2 書けたかを確かめる

**ターミナル C** でビルドし、URDF に展開する。

```bash
colcon build --symlink-install --packages-select sim_description sim_gazebo
```

```bash
source install/setup.bash
```

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro > /tmp/sim_robot.urdf
```

```bash
check_urdf /tmp/sim_robot.urdf
```

**期待される結果:** `Successfully Parsed XML` と、P16 と同じリンクの木が出る。
`grep -c "<gazebo" /tmp/sim_robot.urdf` が 0 なら、取り込みを忘れている。

---

## Step 3 ロボットを置いて、Gazebo だけで動かす

いきなり ROS 2 と繋がず、**まず Gazebo の中だけで動く**ことを確かめる。ここで動かなければ、原因は橋ではない。

### 3.1 置く

**ターミナル A** で、ワールドを動かす。

```bash
gz sim -r src/sim_gazebo/worlds/empty.sdf
```

**ターミナル C** で、展開したファイルからロボットを出す。

```bash
ros2 run ros_gz_sim create -file /tmp/sim_robot.urdf -name sim_robot -z 0.05
```

**期待される結果（ターミナル C）**

```
[INFO] [...] [ros_gz_sim]: Entity creation successful.
```

**期待される結果（ブラウザ）:** ロボットが少し落ちて、地面に水平に立つ。`-z 0.05` は、地面にめり込んだ状態で
始まらないように、少し浮かせて置くためである。

**ターミナル A** に、次の警告が 2 つ出る。**これは無視してよい**。Step 2 の条件 5 のタグが
SDF の決まりに無いという知らせで、タグの効果はある。

```
Warning [Utils.cc:132] ... XML Element[gz_frame_id], child of element[sensor], not defined in SDF. Copying[gz_frame_id] as children of [sensor].
```

ロボットの位置と傾きは、数字でも見られる。

```bash
gz model -m sim_robot -p
```

**期待される結果:** `Pose` の 1 行目（位置）の 3 つ目と、2 行目（傾き）の 3 つの値が、どれもほぼ 0。

> **傾いていたり、`z` が負だったりしたら、P16 の重さを見直す。** 車輪の `inertial` を消して試すと、
> ターミナル A に `link[left_wheel_link] has no <inertial> block defined` と `parent joint[left_wheel_joint] ignored`
> が出て、**車輪そのものが無いロボット**になり、片側に倒れた。P16 の「Gazebo で倒れる」はこれである。

### 3.2 Gazebo のトピックで動かす

**ターミナル C** で、増えたトピックを見る。

```bash
gz topic -l
```

**期待される結果:** Step 1 には無かった `/cmd_vel` `/odom` `/tf` `/joint_states` `/scan` `/camera/image_raw` `/camera/camera_info` がある。

前に進めという指令を、**1 回だけ**送る。

```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.2}'
```

**期待される結果（ブラウザ）:** ゆっくり前へ進み、**止まらない**（動かなければ、もう一度打つ。1 回だけ送る指令は、
相手と繋がる前に出て失われることがある）。

亀とはここが違う。turtlesim は、指令が途絶えると約 1 秒で止まった。**DiffDrive は、最後の指令を守り続ける。**
止めるには、0 を送る。

```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.0}'
```

進んだ距離は、`gz topic -e -n 1 -t /odom` で見られる。

ここまでで、**ロボットは動き、ROS 2 はまだ何も知らない**。ターミナル A の Gazebo は、このまま動かしておく。

---

## Step 4 ROS 2 との橋を架ける

### 4.1 1 本だけ架ける

**ターミナル B** で、`/scan` の橋を架ける。

```bash
ros2 run ros_gz_bridge parameter_bridge /scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan
```

**期待される結果（ターミナル B）**

```
[INFO] [...] [ros_gz_bridge]: Creating GZ->ROS Bridge: [/scan (gz.msgs.LaserScan) -> /scan (sensor_msgs/msg/LaserScan)] (Lazy 0)
```

書き方は「**トピック名 `@` ROS 2 の型 向き Gazebo の型**」である。向きは 1 文字で表す。

| 記号 | 向き | 覚え方 |
|:-:|---|---|
| `[` | Gazebo → ROS 2 | 右の Gazebo から、左の ROS 2 へ開いている |
| `]` | ROS 2 → Gazebo | その逆 |
| `@` | 両方向 | |

**ターミナル C** で見る。

```bash
ros2 topic echo --once /scan --field header
```

**期待される結果（`stamp` の数字は変わる）:**

```
stamp:
  sec: 17
  nanosec: 600000000
frame_id: lidar_link
---
```

`sec` が、現在の時刻ではなく**小さい数**であることに注目する。これは **Gazebo の中で経った時間**である。
ROS 2 のノードの時計とは食い違っているが、この演習では困らない。揃え方は [P20](P20_sim_time.md) で扱う。

確かめたら、**ターミナル B** を `Ctrl+C` で止める。

### 4.2 設定ファイルにまとめる

橋は 7 本要る。長いコマンドの代わりに、**`config/bridge.yaml`** に書く。

| トピック | ROS 2 の型 | Gazebo の型 | 向き |
|---|---|---|---|
| `/cmd_vel` | `geometry_msgs/msg/Twist` | `gz.msgs.Twist` | ROS 2 → Gazebo |
| `/odom` | `nav_msgs/msg/Odometry` | `gz.msgs.Odometry` | Gazebo → ROS 2 |
| `/tf` | `tf2_msgs/msg/TFMessage` | `gz.msgs.Pose_V` | Gazebo → ROS 2 |
| `/joint_states` | `sensor_msgs/msg/JointState` | `gz.msgs.Model` | Gazebo → ROS 2 |
| `/scan` | `sensor_msgs/msg/LaserScan` | `gz.msgs.LaserScan` | Gazebo → ROS 2 |
| `/camera/image_raw` | `sensor_msgs/msg/Image` | `gz.msgs.Image` | Gazebo → ROS 2 |
| `/camera/camera_info` | `sensor_msgs/msg/CameraInfo` | `gz.msgs.CameraInfo` | Gazebo → ROS 2 |

ファイルは、**1 本の橋を 1 つの項目とするリスト**である。1 つの項目に、次の 5 つのキーを書く。

| キー | 書くもの |
|---|---|
| `ros_topic_name` / `gz_topic_name` | それぞれの世界での名前 |
| `ros_type_name` / `gz_type_name` | それぞれの世界での型 |
| `direction` | `GZ_TO_ROS`・`ROS_TO_GZ`・`BIDIRECTIONAL` のどれか（**大文字**） |

<details>
<summary>ヒント：リストの書き方</summary>

項目の先頭のキーだけに `- ` を付け、残りのキーは**同じ深さ**に字下げして並べる。
P09 のパラメータのファイルとは違い、ノード名も `ros__parameters:` も書かない。**パラメータのファイルではない**からである。

</details>

**ターミナル B** で、ファイルを渡して起動する。

```bash
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=src/sim_gazebo/config/bridge.yaml
```

**期待される結果（ターミナル B）:** `Creating ... Bridge` が 7 行出る。`/cmd_vel` だけが `Creating ROS->GZ Bridge`、残りは `Creating GZ->ROS Bridge` である。

**ターミナル C** で確かめる。

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.5}}"
```

**期待される結果（ブラウザ）:** ロボットがその場で左に回り続ける。**ROS 2 の指令が、橋を渡って届いた。**

`"{}"` を送って止めてから、**ターミナル A と B** を `Ctrl+C` で止める。

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"
```

---

## Step 5 launch にまとめて、キーボードで操作する

### 5.1 条件

`launch/sim.launch.py` を書く。

| # | 条件 |
|:-:|---|
| 1 | 引数 `world`（既定 `empty`）で、`worlds/` のどのファイルを使うかを選べる |
| 2 | 引数 `gui`（既定 `true`）を `false` にすると、画面なしで動く |
| 3 | Gazebo は、`ros_gz_sim` の `gz_sim.launch.py` を取り込んで起動する。**起動した時点で時間が進んでいる** |
| 4 | Gazebo を閉じたら、ほかのノードも止まる |
| 5 | `robot_state_publisher` に、xacro を展開したロボットを渡す（P16 と同じ） |
| 6 | `ros_gz_sim` の `create` で、トピック `robot_description` のロボットを `sim_robot` という名前で置く |
| 7 | ブリッジに `config/bridge.yaml` を渡す |

`gz_sim.launch.py` に渡す引数は、次の 2 つである。

| 引数 | 役割 |
|---|---|
| `gz_args` | `gz sim` の後ろに付ける文字列そのもの（`-r`・`-s`・ワールドのパス） |
| `on_exit_shutdown` | `true` にすると、Gazebo が終わったときに launch 全体を止める |

<details>
<summary>ヒント 1：ワールドのパス</summary>

Step 1 の注意のとおり、**ファイル名だけを渡さない**。`FindPackageShare('sim_gazebo')` と `PathJoinSubstitution` で、
`share/sim_gazebo/worlds/` の下のパスを作る。

`empty` に `.sdf` を続けるには、パスの最後の要素を**リスト**にする。リストの中身は、続けて 1 つの文字列になる。

</details>

<details>
<summary>ヒント 2：gz_args の組み立て</summary>

ここも同じで、`-r ` という文字列とワールドのパスをリストに並べる。**`-r` の後ろの空白を忘れない。**

</details>

<details>
<summary>ヒント 3：gui の切り替え</summary>

いちばん単純なのは、取り込みを 2 つ書き、片方に `IfCondition`、もう片方に `UnlessCondition` を付ける形である（P14）。
違いは `gz_args` の `-s` だけになる。

</details>

<details>
<summary>ヒント 4：create の渡し方</summary>

Step 3 では `-file` だった。トピックから受け取るときは、代わりに `-topic` を使う。
コマンドの引数なので、`Node` の `parameters` ではなく `arguments` に、1 語ずつ分けたリストで渡す。

</details>

### 5.2 起動する

`launch/` と `config/` に新しいファイルを足したので、**ターミナル A** でビルドしてから動かす。

```bash
colcon build --symlink-install --packages-select sim_description sim_gazebo
```

```bash
source install/setup.bash
```

```bash
ros2 launch sim_gazebo sim.launch.py
```

**期待される結果（ターミナル A、主要な行）**

```
[create-3] [INFO] [...] [ros_gz_sim]: Waiting messages on topic [robot_description].
[create-3] [INFO] [...] [ros_gz_sim]: Entity creation successful.
[INFO] [create-3]: process has finished cleanly [pid ...]
```

`create` は、ロボットを置いたら終わるのが正しい。番号（`-3`）は、launch に書いた順番で変わる。

`robot_state_publisher` が、最初に 1 度だけ次の警告を出すことがある。

```
[WARN] [...] [robot_state_publisher]: Moved backwards in time, re-publishing joint transforms!
```

自分の時計（現在の時刻）と、届いた `/joint_states` の時刻（Gazebo の時間）が食い違うためである。時計の揃え方は P20 で扱う。

### 5.3 キーボードで操作する

**ターミナル B** で実行する。

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

**期待される結果:** 操作の説明と、`currently:	speed 0.50	turn 1.00` が出る。
**0.5 m/s は、このロボットには速い。** `z` を何度か押して、0.2 くらいまで落としてから動かす（1 回で 1 割下がる）。

| キー | 動き |
|:-:|---|
| `i` / `,` | 前 / 後ろ |
| `j` / `l` | 左回り / 右回り |
| `k` | 止まる |
| `z` / `q` | 遅くする / 速くする |

**期待される結果（ブラウザ）:** キーに合わせてロボットが動き、`k` で止まる。
キーは、**ターミナル B を選んだ状態**で押す（P01 の teleop と同じ）。

### 5.4 ROS 2 の側で見る

動かしながら、**ターミナル C** で順に打つ。

```bash
ros2 topic echo --once /odom --field pose.pose.position
```

```bash
ros2 topic hz /scan
```

```bash
ros2 run tf2_ros tf2_echo odom lidar_link
```

**期待される結果**

- `/odom`: 走った分だけ `x` と `y` が変わっている
- `/scan`: 毎秒 10 回が目標。画面を出していると、10 を下回ることがある
- `tf2_echo`: `odom` から LiDAR までの位置が出る

3 つ目が出るのは、**2 つの送り手の TF が、1 本の木に繋がった**からである。

| 区間 | 送っているもの |
|---|---|
| `odom → base_footprint` | Gazebo の DiffDrive（橋を渡ってくる） |
| `base_footprint → base_link → lidar_link` など | `robot_state_publisher`（P16） |

確かめたら、`Ctrl+C` で止める（`hz` と `tf2_echo` は止めるまで続く）。

### 5.5 `/odom` は本当の位置と合っているか

`/odom` は、**車輪が何回転したかから計算した、推測の位置**である。本当の位置を知っているのは Gazebo だけで、
実機では誰にも分からない。シミュレーションなら、2 つを見比べられる。

launch を起動し直し、teleop の `j` で**その場で 2 秒ほど左に回して**、`k` で止める。**ターミナル C** で、両方の向きを見る。

```bash
ros2 run tf2_ros tf2_echo odom base_footprint
```

```bash
gz model -m sim_robot -p
```

| コマンド | 見る値 | 意味 |
|---|---|---|
| `tf2_echo` | `in RPY (radian)` の 3 つ目 | 車輪の回転から計算した向き |
| `gz model` | `Pose` の 2 行目の 3 つ目 | 本当の向き |

**期待される結果:** 本当の向きのほうが、**約 1.15 倍大きい**（確認時は 2.76 に対して 3.16）。
π（3.14）を超えて回ると、値がマイナスに折り返すので、回しすぎない。

まっすぐ走ったときは合うのに、回るとずれる。車輪の当たり判定が**幅 3 cm の円柱**なので、地面に付くのが車輪の中央ではなく
端になるためと考えられる。1.15 という比は、左右の間隔が 0.23 m ではなく、内側の端どうしの 0.20 m だった場合の計算と合う。

P16 の `sim_robot.urdf.xacro` で、**車輪の `<collision>` だけ**を、半径 0.05 の球（`<sphere>`）に変える。
`<visual>` は円柱のままでよい。球は真下の 1 点だけで地面に付くので、間隔がちょうど 0.23 m になる。
球には向きが無いので、`<collision>` の中の `<origin>` は要らない。

launch を起動し直して、同じことを試す。**期待される結果:** 2 つの向きが、0.01 以内で一致する。

> **推測の位置は、必ずずれていく。** 球にしても、滑れば合わなくなる。地図と LiDAR を使ってこのずれを直すのが、
> P24 の SLAM と P25 の自己位置推定である。

### 5.6 どれくらいの速さで動いているか

```bash
gz topic -e -n 1 -t /stats
```

**期待される結果:** `real_time_factor` の行がある。**1.0 なら実時間と同じ速さ、0.5 なら半分の速さ**である。

このプロジェクトのコンテナ（CPU 8 個）で、LiDAR とカメラを付けたロボットを動かしたときの実測は、次のとおりだった。

| 起動のしかた | `real_time_factor` | `/scan`（目標 10 Hz） |
|---|:-:|:-:|
| `gui:=false` | 1.00 | 10.0 Hz |
| `gui:=true` | 0.56〜1.00 の間で揺れる | 約 7.5 Hz |

**画面が要らないときは `gui:=false` にする。** 動きが遅いのは設定の誤りではなく、CPU だけで描いているためである。

---

## Step 6 わざと間違える

どれも、**エラーで止まらない**のが厄介な点である。1 つずつ起こし、直してから次へ進む。
直したら launch を `Ctrl+C` で止めて起動し直す。

### 6.1 向きを逆にする

`bridge.yaml` の `/scan` の `direction` を `ROS_TO_GZ` に変えて起動し、**ターミナル C** で見る。

```bash
ros2 topic list
```

```bash
ros2 topic info /scan
```

**期待される結果:** `/scan` は**一覧に出る**。しかし `Publisher count: 0`、`Subscription count: 1` で、
`ros2 topic echo /scan` には何も流れない。橋が「受け取る側」になってしまい、送り手が誰もいない。

**一覧に名前があることは、データが来ている証拠にならない。** 見るのは `Publisher count` である。

`/cmd_vel` の向きを逆にすると、反対に、指令を送ってもロボットが動かない。

### 6.2 型を間違える

`/odom` の `gz_type_name` を `gz.msgs.Pose` に変えて起動する。

**期待される結果（ターミナル A）:** `/odom` だけ橋が架からず、次の警告が 1 秒ごとに繰り返される。

```
[WARN] [...] [ros_gz_bridge]: Failed to create a bridge for topic [/odom] with ROS2 type [nav_msgs/msg/Odometry] to topic [/odom] with Gazebo Transport type [gz.msgs.Pose]: No template specialization for the pair
```

**橋を架けられる型の組み合わせは、決まっている。** `No template specialization for the pair` は「その組は無い」という意味である。
Gazebo 側の正しい型は、`gz topic -i -t /odom` で分かる。

### 6.3 フレームの名前を指定しない

`sim_robot.gazebo.xacro` の LiDAR から `<gz_frame_id>` を消して起動し、**ターミナル C** で見る。

```bash
ros2 topic echo --once /scan --field header
```

**期待される結果:** `frame_id` が、`lidar_link` ではなく次の名前になる。

```
frame_id: sim_robot::base_footprint::lidar
```

これは **Gazebo の中での住所**（モデル::リンク::センサ）で、TF の木にそんな名前のフレームは無い。
「このデータはどこから見たものか」が分からないので、RViz2 での表示も、P24 の地図作りもできなくなる。

リンクが `base_footprint` になっているのは、Gazebo が URDF を読むときに、**固定の関節で繋がったリンクを
1 つにまとめる**ためである。`lidar_link` という名前は、Gazebo の中には残っていない。

### 6.4 センサのシステムを外す

`empty.sdf` から `Sensors` の行を消して起動し、**ターミナル C** で、2 つの世界を見比べる。

```bash
gz topic -l
```

```bash
ros2 topic list
```

**期待される結果:** Gazebo 側には `/scan` も `/camera/image_raw` も**無い**。`/odom` はある。
一方、ROS 2 側には `/scan` が**ある**。橋は、向こう岸に誰もいなくても架かるからである。

**「ROS 2 に来ない」ときは、まず `gz topic -l` を見る。** 向こうに無ければ、橋をいくら直しても来ない。

```mermaid
flowchart TB
    A["ROS 2 にデータが来ない"] --> B{"gz topic -l に<br/>あるか"}
    B -->|"無い"| C["ワールドのシステムか<br/>ロボットのプラグインを直す"]
    B -->|"ある"| D{"gz topic -e で<br/>流れているか"}
    D -->|"流れない"| E["一時停止していないか見る"]
    D -->|"流れる"| F["bridge.yaml の<br/>名前・型・向きを直す"]
classDef default fill:#000,stroke:#fff,color:#fff
class A,B,C,D,E,F default
```

---

## Step 7 部屋と迷路を作る

P21 以降で使うワールドを 2 つ作る。`empty.sdf` を写し、壁を足す。

| ファイル | 条件 |
|---|---|
| `worlds/room.sdf` | ワールド名は `room`。5 m 四方を高さ 0.5 m の壁で囲み、ロボットの正面 1.5 m に、1 辺 0.4 m の**赤い箱**を 1 つ置く（P22 で色を探すのに使う） |
| `worlds/maze.sdf` | ワールド名は `maze`。6 m 四方を壁で囲み、中に仕切りの壁を 2 枚以上置く。通路は 1 m 以上空ける |

ロボットは原点に、x の正の向きを正面にして出る。**原点の周りには何も置かない。**

<details>
<summary>ヒント</summary>

壁も箱も、地面と同じ「動かないモデル」で、形が `<box>` に変わるだけである。

`<pose>` は**箱の中心**の位置である。高さ 0.5 m の壁を地面に立てるなら、z は 0 ではなく 0.25 になる。
色は、`visual` の中の `material` に `ambient` と `diffuse` を書く（赤・緑・青・不透明度を 0〜1 で）。

</details>

`worlds/` にファイルを足したので、ビルドしてから動かす。

```bash
colcon build --symlink-install --packages-select sim_gazebo
```

```bash
ros2 launch sim_gazebo sim.launch.py world:=room
```

**期待される結果（ブラウザ）:** 壁に囲まれた中にロボットがいて、正面に赤い箱がある。
斜め上から見下ろした画面なので、小さく見える。マウスのホイールで近づける。

**ターミナル C** で、正面の距離を見る。

```bash
gz topic -e -n 1 -t /scan | grep "^ranges" | sed -n 181p
```

**期待される結果:** `ranges:` に続けて **1.25〜1.3** くらいの値が出る。360 本の光は真後ろ（−π）から始まるので、
**ちょうど半分の 181 本目が正面**である。箱の手前の面までは 1.5 − 0.2 = 1.3 m で、LiDAR を前に付けた分だけ短くなる
（0.05 m 前なら 1.25）。

RViz2 で見ると、壁の形がそのまま点で映る。**ターミナル B** で起動する。

```bash
rviz2
```

左下の「Add」から `RobotModel`（`Description Topic` を `/robot_description`）と `LaserScan`（`Topic` を `/scan`）を足し、
`Global Options` の `Fixed Frame` を `odom` にする。

**期待される結果（ブラウザ）:** 四角い壁と、箱の手前の面が点の列で現れる。箱の陰になった壁は、点が途切れる。

カメラの画像は、`rqt_image_view` で見られる。

確かめたら `world:=maze` でも起動し、teleop で壁にぶつからずに走ってみる。
終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、`teleop_twist_keyboard` でロボットを操作できて、`/scan` と `/odom` が ROS 2 の側で見えれば、
P19 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. `/imu` を Gazebo から ROS 2 へ渡したい。`parameter_bridge` の引数で書くと、型の間に入る記号は `@` `[` `]` のどれか。
2. `ros2 topic list` に `/scan` があるのに、データが来ない。次に打つコマンドを 2 つ挙げよ。それぞれ何を見るか。
3. ロボットに LiDAR の `<sensor>` を書いたのに、`gz topic -l` に `/scan` が無い。どこを疑うか。
4. `/cmd_vel` を 1 回だけ送った。turtlesim の亀と、このロボットで、その後の動きはどう違うか。
5. `odom → base_footprint` と `base_link → lidar_link` の TF は、それぞれ誰が送っているか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Unable to find or download file` で Gazebo が終わる | ワールドのパスが違う。または `worlds/` が `data_files` に無い | `ls install/sim_gazebo/share/sim_gazebo/worlds` で、あるか確かめる。足したらビルドする |
| 自分の壁や光が出ない。ロボットのセンサも働かない | 名前だけを渡し、Gazebo に付いている見本の `empty.sdf` を開いている | パス付きで渡す（Step 1.3） |
| 画面は出るが、何も動かない。`/odom` も流れない | 一時停止している（`-r` が無い） | 左下の再生ボタンを押す。launch の `gz_args` に `-r` を足す |
| ロボットが出ない。`create` が `Waiting messages on topic` で止まる | `robot_state_publisher` が動いていない | ターミナル A のエラーを見る。xacro の書き間違いが多い |
| ロボットが傾く・沈む・車輪が無い | `inertial` が無いリンクがある | ターミナル A の `has no <inertial> block defined` を探す（P16） |
| `create` を 2 回打ったのに 1 台しかいない | 同じ名前のモデルは増えない。`successful` と出ても増えていない | 別の `-name` を付けるか、`-allow_renaming true` を付ける |
| `invalid direction [gz_to_ros]` | `direction` が小文字 | `GZ_TO_ROS` にする |
| `both ros_type_name and gz_type_name must be set` | 型のキーが足りないか、綴りが違う | 5 つのキーを確かめる |
| `No template specialization for the pair` | 型の組み合わせが違う | Step 6.2 |
| 向きも型も合っているのに来ない | `gz_topic_name` が違う。**橋は黙って架かる** | `gz topic -l` の名前と 1 文字ずつ比べる |
| リセットしたら、ロボットが消えた | 後から `create` で置いたものは、リセットで消える | launch を起動し直す（[P20](P20_sim_time.md) の Step 7） |
| 指令を止めたのに走り続ける | DiffDrive は最後の指令を守る | `k` を押すか、`"{}"` を送る |
| 動きが遅い・カクつく | CPU で描いている（仕様） | `gui:=false` にする |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) の 6 章を参照する。

---

## 到達確認の答え

1. `[`。Gazebo から ROS 2 への向きである。
2. `ros2 topic info /scan` で、`Publisher count` が 0 でないかを見る。0 なら、橋の向きが逆か、橋が架かっていない。
   `gz topic -l`（または `gz topic -e -t /scan`）で、Gazebo の側に出ているかを見る。無ければ、橋ではなく Gazebo の側の問題である。
3. ワールドに `Sensors` のシステムがあるかどうか。センサはロボットに書くが、**計算するのはワールドの側**である。
4. 亀は約 1 秒で止まる。このロボットは、次の指令が来るまで走り続ける。
5. `odom → base_footprint` は Gazebo の DiffDrive が送り、橋を渡って届く。`base_link → lidar_link` は `robot_state_publisher` が URDF から計算して送る。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たすパッケージをコンテナの一時的なワークスペースで動かして確認した（Gazebo Sim 8.15.0、ros_gz 1.0.24、teleop_twist_keyboard 2.4.1）。Step 1〜6 のコマンドの出力・警告・エラー文、システムを 1 つずつ外したときの動き、`real_time_factor`、`/odom` と本当の向きの差（車輪の当たり判定が円柱のときと球のとき）は実測。コードは載せない方針のため省略。Gazebo の画面（`gui:=true`）と RViz2 の `/scan` の表示は、別の仮想画面を撮って確認したが、ブラウザ（noVNC）では未確認。迷路を teleop で走り切ること、`rqt_image_view` の表示、PyCharm での操作も未確認 |
