# P24 SLAM ★3

| 項目 | 内容 |
|---|---|
| ステージ | S5 自律移動 |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | `slam_toolbox`、`nav2_map_server`、P19 の `maze` ワールド、RViz2、ブラウザ（noVNC） |
| 作るもの | `sim_navigation` パッケージ（SLAM の設定と launch）と、迷路の地図（`maze.pgm`・`maze.yaml`） |
| 前提 | [P20](P20_sim_time.md) までの `sim.launch.py`（`/clock` の橋渡しと `use_sim_time`）。[P15](P15_tf2.md) の TF。走らせるのは teleop でも [P21](P21_obstacle_avoider.md) でもよい |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P24 |
| 対応する公式チュートリアル | 無い（[`slam_toolbox` の README](https://github.com/SteveMacenski/slam_toolbox) を参照） |

**目的:** センサ（`/scan`）とオドメトリ（`/odom`）から、地図を作る。
ここで作った地図の上を、[P25](P25_nav2.md) でロボットが自分で走る。

**ファイルは自分で書く。** 本書に載せるのは、条件・使う部品・段階的なヒントまでで、完成した launch は載せない。

本書のコマンドの出力と数値は、このプロジェクトのイメージ（slam_toolbox 2.8.5、nav2_map_server 1.3.13、
Gazebo Sim 8.15.0）で、条件を満たすパッケージを動かして確かめた。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：SLAM がすることと、ターミナル](#0-準備slam-がすることとターミナル)
1. [Step 1 パッケージと設定ファイルを作る](#step-1-パッケージと設定ファイルを作る)
2. [Step 2 launch を書いて、動き始めるのを確かめる](#step-2-launch-を書いて動き始めるのを確かめる)
3. [Step 3 迷路を走らせて、地図を広げる](#step-3-迷路を走らせて地図を広げる)
4. [Step 4 地図を保存して読む](#step-4-地図を保存して読む)
5. [Step 5 map → odom は何を直しているのか](#step-5-map--odom-は何を直しているのか)
6. [Step 6 わざと間違える](#step-6-わざと間違える)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：SLAM がすることと、ターミナル

### 0.1 地図と位置は、どちらも最初は分からない

地図を描くには、LiDAR の点を「いま自分がいる場所」から打つ必要がある。
ところが、その場所は `/odom` から分かるだけで、`/odom` は走るほどずれていく（P19 の Step 5.5）。

**SLAM**（Simultaneous Localization and Mapping、自己位置推定と地図作成の同時実行）は、
新しいスキャンを、これまでに描いた地図に**重ね合わせて**、位置のずれを直しながら地図を描き足す。

直した分は、`/odom` を書き換えるのではなく、**TF の木の根元に 1 段足して**表す。

```mermaid
flowchart LR
    M["map"] -->|"slam_toolbox<br/>（ずれの補正）"| O["odom"]
    O -->|"Gazebo の DiffDrive<br/>（車輪からの推測）"| F["base_footprint"]
    F -->|"robot_state_publisher"| B["base_link"]
    B -->|"robot_state_publisher"| L["lidar_link"]
classDef default fill:#000,stroke:#fff,color:#fff
class M,O,F,B,L default
```

| 知りたいこと | 引く TF |
|---|---|
| 地図の上での、本当に近い位置 | `map → base_footprint` |
| 車輪だけから推測した位置 | `odom → base_footprint` |
| 2 つの差（これまでに溜まったずれ） | `map → odom` |

SLAM が動くには、`map → odom` より下の **3 区間が、先に全部そろっている**必要がある。

### 0.2 ターミナル

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | RViz2 を見る |
| **エディタ** | Mac で PyCharm | ファイルを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | シミュレーションを動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | SLAM を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | ロボットを走らせる |
| **ターミナル D** | Mac で `./scripts/sh.sh` | RViz2 を動かす |
| **ターミナル E** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に `./scripts/up.sh` を実行する。
コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

`slam_toolbox` と `nav2_map_server` は、コンテナに入っている。追加するものは無い。

---

## Step 1 パッケージと設定ファイルを作る

### 1.1 パッケージ

`src/` に **`sim_navigation`**（ament_python）を作る。P25 でも同じパッケージを使う。

| # | 条件 |
|:-:|---|
| 1 | `config/`・`launch/`・`maps/` の 3 つのフォルダを持つ |
| 2 | `setup.py` の `data_files` で、3 つとも `share/sim_navigation/` の下に置かれるようにする |
| 3 | `package.xml` に、`slam_toolbox` と `nav2_map_server` を `exec_depend` で書く |

`maps/` は、まだ空でよい。

### 1.2 slam_toolbox の動かし方は 1 つではない

付属の launch を見る。**ターミナル E** で打つ。

```bash
ls /opt/ros/jazzy/share/slam_toolbox/launch /opt/ros/jazzy/share/slam_toolbox/config
```

**期待される結果（launch の主要なもの）:** 名前の付き方に決まりがある。

| launch | 使いどころ |
|---|---|
| `online_async_launch.py` | **走りながら**描く。計算が間に合わなければ、スキャンを**飛ばして**最新に追いつく |
| `online_sync_launch.py` | 走りながら描く。スキャンを飛ばさず、全部処理しようとする |
| `offline_launch.py` | 記録したデータから、後で描く |
| `localization_launch.py` | 出来上がった地図の上で、位置だけを推定する |

このプロジェクトは CPU だけで Gazebo も動かしているので、遅れても止まらない **online async** を使う。

### 1.3 設定ファイルは、付属のものを写して始める

`slam_toolbox` の設定は 60 項目近くある。ゼロから書かず、付属のファイルを**まるごと写す**。
**ターミナル E** で打つ。

```bash
cp /opt/ros/jazzy/share/slam_toolbox/config/mapper_params_online_async.yaml src/sim_navigation/config/slam.yaml
```

> ⚠️ **変えたい項目だけを書いた、短いファイルにしない。** 書かなかった項目は、付属のファイルの値ではなく、
> プログラムに組み込まれた値になる。何が使われているのかが、ファイルから分からなくなる。

写したファイルを開き、このロボットに合っているかを確かめる。

| 項目 | 付属の値 | どうするか |
|---|---|---|
| `odom_frame` / `map_frame` | `odom` / `map` | そのまま |
| `base_frame` | `base_footprint` | そのまま（P16 で同じ名前にした） |
| `scan_topic` | `/scan` | そのまま |
| `mode` | `mapping` | そのまま |
| `resolution` | 0.05 | そのまま。地図の 1 マスが 5 cm になる |
| `minimum_travel_distance` / `minimum_travel_heading` | 0.5 / 0.5 | そのまま。前に使ったスキャンから 0.5 m 進むか 0.5 rad 回るまで、次のスキャンを足さない |
| **`max_laser_range`** | 20.0 | **10.0 に変える**。P19 の LiDAR が届くのは 10 m までである |
| **`map_update_interval`** | 5.0 | **2.0 に変える**。`/map` を描き直す間隔（秒）。広がる様子が見やすくなる |

**変えるのは 2 行だけである。** 付属の値のままでも、この迷路の地図は描けた。

---

## Step 2 launch を書いて、動き始めるのを確かめる

### 2.1 slam_toolbox はライフサイクルノードである

付属の launch の中身を見る。

```bash
less /opt/ros/jazzy/share/slam_toolbox/launch/online_async_launch.py
```

`Node` ではなく `LifecycleNode` で起動し、`CONFIGURE` と `ACTIVATE` を送っている。
[P17](P17_lifecycle_node.md) で手で打った `ros2 lifecycle set` を、launch が代わりにしている。
だから、**`ros2 run` で起動しただけでは、地図は作られない。** 自分で一から書かず、この launch を取り込む。

受け取る引数は、次の 4 つである。

| 引数 | 既定 | 役割 |
|---|---|---|
| `slam_params_file` | 付属の `mapper_params_online_async.yaml` | 設定ファイルのパス |
| `use_sim_time` | `true` | `/clock` の時刻を使うか |
| `autostart` | `true` | 自動で `active` まで進めるか |
| `use_lifecycle_manager` | `false` | 外の管理役（P25 で出てくる）に任せるか |

### 2.2 条件

`sim_navigation/launch/slam.launch.py` を書く。

| # | 条件 |
|:-:|---|
| 1 | 引数 `use_sim_time`（既定 `true`）を持つ |
| 2 | `slam_toolbox` の `online_async_launch.py` を取り込む |
| 3 | 取り込むときに、`slam_params_file` へ自分の `config/slam.yaml` を、`use_sim_time` へ引数の値を渡す |
| 4 | **シミュレーションは含めない。** 起動し直す単位を分けておくためである |

<details>
<summary>ヒント 1：使う部品</summary>

全部 P14 と P19 で使ったものである。`DeclareLaunchArgument`・`IncludeLaunchDescription`・
`PythonLaunchDescriptionSource`・`PathJoinSubstitution`・`FindPackageShare`・`LaunchConfiguration`。

</details>

<details>
<summary>ヒント 2：引数の渡し方</summary>

`IncludeLaunchDescription` の `launch_arguments` に、辞書の `.items()` を渡す。
キーは、上の表の引数名そのままである。**綴りを間違えてもエラーにはならず**、付属の設定で動いてしまう。

</details>

**ターミナル E** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_navigation
```

### 2.3 起動する

**ターミナル A** で、シミュレーションを動かす。RViz2 を見るので、Gazebo の画面は出さない。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_gazebo sim.launch.py world:=maze gui:=false
```

ロボットが出てから（`Entity creation successful.`）、**ターミナル B** で SLAM を動かす。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_navigation slam.launch.py
```

**期待される結果（ターミナル B、主要な行）**

```
[async_slam_toolbox_node-1] [INFO] [...] [slam_toolbox]: Configuring
[INFO] [launch.user]: [LifecycleLaunch] Slamtoolbox node is activating.
[async_slam_toolbox_node-1] [INFO] [...] [slam_toolbox]: Activating
[async_slam_toolbox_node-1] Registering sensor: [Custom Described Lidar]
```

**最後の `Registering sensor` が、最初のスキャンを受け取れた印である。**
`Info: clipped range threshold to be within minimum and maximum range!` が一緒に出るが、地図は問題なくできた。

### 2.4 確かめる

**ターミナル E** で、順に打つ。

```bash
source install/setup.bash
```

```bash
ros2 lifecycle get /slam_toolbox
```

**期待される結果:** `active [3]`

```bash
ros2 param get /slam_toolbox map_update_interval
```

**期待される結果:** `Double value is: 2.0`。`5.0` なら、自分の `slam.yaml` が読まれていない（ヒント 2）。

```bash
ros2 topic echo --once /map --field info
```

**期待される結果（主要な行）:** `resolution` は 0.05、`width` と `height` は 110〜120 くらい。
`/map` の型は `nav_msgs/msg/OccupancyGrid` で、**升目に区切った 1 枚の絵**である。

| 升目の値 | 意味 |
|:-:|---|
| 0 | 何も無い（通れる） |
| 100 | 壁がある |
| −1 | まだ見ていない |

```bash
ros2 run tf2_ros tf2_echo map base_footprint
```

**期待される結果:** 最初に `Invalid frame ID "map"` が出ることがあるが、すぐに位置が出始める。`Ctrl+C` で止める。

---

## Step 3 迷路を走らせて、地図を広げる

### 3.1 RViz2 で見る

**ターミナル D** で起動する。

```bash
rviz2 --ros-args -p use_sim_time:=true
```

| 操作 | 内容 |
|---|---|
| `Global Options` の `Fixed Frame` | `map` にする |
| 「Add」→「By topic」 | `/map` の `Map` と、`/scan` の `LaserScan` を足す |
| 「Add」→「By display type」 | `RobotModel`（`Description Topic` を `/robot_description`）と `TF` を足す |

**期待される結果（ブラウザ）:** 左右の壁に挟まれた、細長い範囲だけが描かれている。
**明るい所が「通れる」、黒が「壁」、暗い灰色が「まだ見ていない」**である。

`Map` に `No map received` と出て何も映らないときは、`Map` の `Topic` を開き、
`Durability Policy` を `Transient Local` にする（P07）。

### 3.2 走らせる

**ターミナル C** で、teleop を動かす。

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

**きれいな地図にするこつは、ロボットを驚かせないこと**である。

| こつ | 理由 |
|---|---|
| `z` で 0.2〜0.3 くらいまで落とす | 検証では、0.5 のまま走ると `/odom` が 0.28 m ずれた（Step 5） |
| **壁にぶつけない** | 車輪が空回りし、`/odom` が大きく狂う（Step 6.3） |
| 走る・回るを分ける | 回りながら進むと、前後のスキャンが重なりにくい |
| 一度通った所に戻る | 前に描いた壁と見比べて、ずれを直せる |

迷路には仕切りが 2 枚ある。**仕切りの向こう側は、回り込まないと見えない。**
検証では、出発点から見て次の順に走らせた（x は前、y は左。単位は m）。

```
(0,0) → (0,-2) → (2,-2) → (2,0) → (2,-2) → (0,-2) → (0,2) → (-2,2) → (-2,0)
```

自分の迷路の形が違えば、「右の部屋を見て、戻って、左の部屋を見る」と読み替える。

> P21 の `obstacle_avoider` に走らせてもよい。ただし、**避けるだけで、まだ見ていない所を探しはしない。**
> 検証では、約 2 分 15 秒走らせても右の部屋に入らず、地図の右側が灰色のまま残った。残った所は、
> `obstacle_avoider` を止めてから teleop で埋める。

**期待される結果（ブラウザ）**

- 角を曲がるたびに、新しい壁が描き足される
- 遠くの床は、はじめは**点々**になる。光の間隔が広がって、当たらない升目があるためである。近づくと埋まる
- 0.5 m 進むか 0.5 rad 回るまでは、何も増えない（`minimum_travel_distance` と `minimum_travel_heading`）

全部の壁が線になったら、`k` で止める。**DiffDrive は最後の指令を守り続ける**ので、teleop を `Ctrl+C` で閉じる前に、必ず `k` を押す。

---

## Step 4 地図を保存して読む

### 4.1 保存する

`/map` は、ノードを止めると消える。**SLAM を動かしたまま、ターミナル E** でファイルにする。

```bash
ros2 run nav2_map_server map_saver_cli -f src/sim_navigation/maps/maze
```

**期待される結果（主要な行）:** 升目の数は、地図の大きさで変わる。

```
[WARN] [...] [map_io]: Image format unspecified. Setting it to: pgm
[INFO] [...] [map_io]: Received a 120 X 119 map @ 0.05 m/pix
[INFO] [...] [map_saver]: Map saved successfully
```

しきい値と画像の形式が `unspecified` という WARN が出るが、既定の値を使うという知らせで、問題ない。

- `-f` には**拡張子を付けない**。`maze.pgm` と `maze.yaml` の 2 つができる
- フォルダは作ってくれない。無い場所を書くと、`Unable to open file` と `Failed to save the map` で終わる
- `Failed to spin map subscription` で終わったら、もう一度打つ。**2 秒待っても `/map` が届かなかった**という意味で、
  CPU が混んでいるときに起きた。待つ時間は、後ろに `--ros-args -p save_map_timeout:=10.0` を付けると延ばせる

### 4.2 絵を見る

`maze.pgm` は、ただの白黒画像である。Mac の Finder で `ros2_ws/src/sim_navigation/maps/` を開き、「プレビュー」で見る。

| 色 | 画素の値 | 意味 |
|---|:-:|---|
| 白 | 254 | 通れる |
| 黒 | 0 | 壁 |
| 灰色 | 205 | まだ見ていない |

**期待される結果:** 外壁の四角と、上から下がる仕切り、下から伸びる仕切りが見える。
仕切りが**細い 2 本線**になるのは、両側から見た面が別々に描かれ、壁の中身は見えないからである。

**ここが到達確認である。** 壁が二重にずれていたり、斜めに傾いたりしていれば、描き直す。
SLAM を起動し直せば、白紙から始まる。

### 4.3 maze.yaml を読む

```bash
cat src/sim_navigation/maps/maze.yaml
```

**期待される結果（`origin` は手元で違う）:**

```
image: maze.pgm
mode: trinary
resolution: 0.050
origin: [-2.986, -2.974, 0]
negate: 0
occupied_thresh: 0.65
free_thresh: 0.196
```

| 項目 | 意味 |
|---|---|
| `image` | 絵のファイル名。**この YAML から見た場所**なので、2 つは同じフォルダに置く |
| `resolution` | 1 画素が何 m か。120 画素なら 6 m |
| `origin` | 絵の**左下の角**が、`map` フレームのどこか（x, y, 向き） |

`map` の原点は、**SLAM を始めたときにロボットがいた場所**である。迷路の中心でも、絵の角でもない。
P25 で「ロボットは地図のどこにいるか」を教えるときに、これが効く。

保存したファイルは `src/` にある。P25 では `install/` の側から読むので、ビルドしておく。

```bash
colcon build --symlink-install --packages-select sim_navigation
```

---

## Step 5 map → odom は何を直しているのか

走り終えたロボットの位置を、3 通りで見比べる。**ターミナル E** で、順に打つ（1 つずつ `Ctrl+C` で止める）。

```bash
ros2 run tf2_ros tf2_echo odom base_footprint
```

```bash
ros2 run tf2_ros tf2_echo map base_footprint
```

```bash
gz model -m sim_robot -p
```

検証では、約 0.5 m/s で上の道順を走った後、次のようになった。

| 見方 | x | y | 向き（rad） |
|---|:-:|:-:|:-:|
| `odom → base_footprint`（車輪だけ） | −2.00 | 0.14 | −1.58 |
| `map → base_footprint`（SLAM が直した） | −2.28 | 0.13 | −1.70 |
| `gz model`（本当の位置） | −2.27 | 0.08 | −1.70 |

車輪だけの推測は、x が約 0.28 m、向きが約 0.11 rad ずれていた。SLAM が直した位置は、本当の位置と 5 cm ほどしか違わない。

**期待される結果:** 数字は違っても、`map` から見た位置のほうが、本当の位置に近い。

このとき `map → odom` は、`(-0.31, -0.24)`、向き −0.12 だった。
**`map → odom` は、車輪の推測に足すべき「直し」の量**である。ずれが無いうちは、ほぼ 0 になる。

> **`map → base_footprint` は、直した瞬間に飛ぶことがある。** `odom → base_footprint` は、ずれていくが飛ばない。
> だから、障害物をよけるような細かい制御には `odom` を、遠くの目的地までの道順には `map` を使う。P25 で両方が出てくる。

---

## Step 6 わざと間違える

ここからは、`maps/maze` を**上書きしない**ように注意する。
試すたびに、ターミナル A と B の両方を起動し直す（P20 の Step 7）。

### 6.1 odom → base_footprint を無くす

`sim_gazebo/config/bridge.yaml` の `/tf` の項目を、`#` で外す（P19 の Step 5.4 の表で、Gazebo が送っていた区間である）。
ビルドしてから、A、B の順に起動する。

**期待される結果**

- `ros2 lifecycle get /slam_toolbox` は、`active [3]` のまま
- `ros2 topic info /map` は、`Publisher count: 1`。**配り手はいる**
- しかし `ros2 topic echo --once /map --field info` は、何も出ないまま待ち続ける
- **ターミナル B** に `Registering sensor` が出ず、次の行が数秒ごとに増える

```
[async_slam_toolbox_node-1] [INFO] [...] [slam_toolbox]: Message Filter dropping message: frame 'lidar_link' at time 19.400 for reason 'discarding message because the queue is full'
```

スキャンは届いているが、**`odom` から見て `lidar_link` がどこかが分からない**ので、待ち行列に溜め、あふれた分を捨てている。
**ERROR でも WARN でもなく INFO** なので、見落としやすい。

この文を見たら、上流の TF を引いてみる。`map` ではなく **`odom` から**引くのがこつである。

```bash
ros2 run tf2_ros tf2_echo odom lidar_link
```

**期待される結果:** `Invalid frame ID "odom"` が続く。原因は SLAM ではなく、橋のほうだと分かる。

確かめたら、`#` を外してビルドし直す。

### 6.2 use_sim_time を揃えない

**先に予想する。** SLAM だけを実時間にしたら、地図はどうなるだろうか。**ターミナル B** で試す。

```bash
ros2 launch sim_navigation slam.launch.py use_sim_time:=false
```

**期待される結果:** `ros2 param get /slam_toolbox use_sim_time` は `False` なのに、**地図は普通にできる。**
検証では、`/clock` の橋渡しを外しても、同じようにできた。

P20 で見た `clock_check` は、自分の時計の「いま」で TF を引いたので失敗した。
`slam_toolbox` が出す `/map` には、`use_sim_time` が `false` でもシミュレーションの時刻が付いていた。
自分の時計ではなく、**スキャンに付いている時刻**をもとに計算していると考えられる。

| ノードの作り | 時計が揃っていないと |
|---|---|
| 届いたデータの時刻（`header.stamp`）で TF を引く | 動いてしまう |
| 自分の `now()` で TF を引く | `extrapolation` で失敗する（P20 の Step 6） |

> **「動いたから、揃っている」とは言えない。** どちらの作りかは、外からは分からない。
> この後の P25 では、たくさんのノードを同時に動かす。**シミュレーションでは、全部を `true` に揃える**、という決まりは変わらない。

確かめたら、引数なしで起動し直す。

### 6.3 壁に押しつける

地図がかなり描けたところで、teleop でロボットを壁に押しつけ、**そのまま 15 秒ほど前進させ続ける**。

**期待される結果（ブラウザ）:** 正しかった地図が、目の前で壊れていく。壁が何本も重なったり、壁の外に部屋が伸びたりする。

ロボットは動いていないのに、車輪は回り続けている。`/odom` は「前に進んでいる」と言い、
LiDAR は「景色が変わらない」と言う。食い違いが大きくなると、重ね合わせでは直しきれない。

検証では、指令を出したままにした別の回で、`map → odom` が **2.9 m** まで開き、迷路は斜めにつぶれた。

**一度壊れた地図は、戻らない。** B を起動し直して描き直す。だから Step 4 の保存は、きれいなうちに何度でもしておく。

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

保存した `maze.pgm` が迷路の形になっていて、次の 5 問に答えられれば、P24 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `map → odom` と `odom → base_footprint` は、それぞれ誰が送っているか。分けてある理由は何か。
2. SLAM は `active` なのに、`/map` に何も流れない。次に打つコマンドは何か。何を見るか。
3. `maze.pgm` の灰色と白は、どう違うか。灰色が残っているとき、何をすれば減るか。
4. `maze.yaml` の `origin` は何を表すか。`map` の原点は、迷路のどこになるか。
5. `use_sim_time` を `false` にしても地図ができた。それでも `true` に揃えるのはなぜか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Registering sensor` が出ず、`queue is full` が続く | `odom` から `lidar_link` までの TF が、どこかで切れている | Step 6.1。`tf2_echo odom lidar_link` を引く |
| `frame '...' at time` の名前が `lidar_link` でない | LiDAR の `gz_frame_id` が無い | P19 の Step 6.3 |
| `the timestamp on the message is earlier than all the data in the transform cache` が 1〜2 回出る | TF が溜まる前のスキャンを捨てた | 起動直後だけなら無視してよい |
| 上と同じ文や、`Detected jump back in time` `TF_OLD_DATA` が**続く** | シミュレーションを起動し直した。または、前のシミュレーションが残っていて**2 つ動いている** | A も B も止め、`ros2 node list` が空になるのを見てから、起動し直す |
| `slam.yaml` を直したのに効かない | launch の引数名の綴り違いで、付属の設定で動いている | Step 2.4 の `ros2 param get` で確かめる |
| `ros2 run slam_toolbox async_slam_toolbox_node` で動かしても、何も起きない | `unconfigured` のまま | launch から起動する（Step 2.1） |
| RViz2 で、地図が出ずにロボットだけ出る | `Fixed Frame` が `odom`、または `Map` の `Durability Policy` が合わない | Step 3.1 |
| 走っているのに、地図が増えない | まだ 0.5 m も 0.5 rad も動いていない | もう少し動かす |
| 壁が二重・斜めになる | ぶつかった、または急に回った | B を起動し直して、ゆっくり描き直す |
| `Failed to spin map subscription` | 2 秒以内に `/map` が届かなかった | もう一度打つ。続くなら、`/map` が流れているかを見る（Step 4.1） |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `map → odom` は `slam_toolbox`、`odom → base_footprint` は Gazebo の DiffDrive（橋を渡って届く）。
   車輪の推測は飛ばずに滑らかで、SLAM の補正は正確だが飛ぶことがある。性質が違うので、混ぜずに 2 段に分けてある。
2. `ros2 run tf2_ros tf2_echo odom lidar_link`。引けなければ、TF が切れている。引けるなら、`ros2 topic hz /scan` でスキャンが来ているかを見る。
3. 白は「光が通ったので、何も無いと分かった」、灰色は「まだ見ていない」。そこが見える場所まで走らせると減る。
4. 絵の左下の角が、`map` フレームのどこにあるか。`map` の原点は、SLAM を始めたときのロボットの位置である。
5. `slam_toolbox` は、スキャンに付いた時刻で計算するので、たまたま困らなかっただけである。
   自分の時計で TF を引くノード（P20 の `clock_check` など）は、揃っていないと失敗する。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす `sim_navigation` を、P20 までのロボット・`maze` ワールド（画面なし）と一緒に、検証用のコンテナ（このプロジェクトと同じイメージ）で動かして確認した（slam_toolbox 2.8.5、nav2_map_server 1.3.13、Gazebo Sim 8.15.0。launch は載せない方針のため省略）。地図は、位置を見て走る検証用のノードで約 0.5 m/s で走らせて作り、保存した画像が迷路の形になることを目で確かめた。付属の設定のままでも、2 行を変えた設定でも、同じ形になった。Step 2・4・5・6 の出力と数値は実測。RViz2 の表示（地図・スキャン・ロボット）と 6.3 の壊れ方は、検証用の仮想画面を撮って確認した。P21 の条件を満たすノード（`linear_speed` 0.3）で走らせた地図も、3 回保存して確かめた。ブラウザ（noVNC）での見え方、RViz2 の「Add」からの操作、teleop で走らせた場合、Mac で `.pgm` を開くこと、PyCharm での操作は未確認 |
