# P27 rosbag2 の記録と解析 ★3

| 項目 | 内容 |
|---|---|
| ステージ | S6 記録・解析・連携 |
| 難易度 / 目安 | ★3 / 5 時間 |
| 使うもの | P19 のシミュレータ、P25 の Nav2、P26 の `patrol`、Mac の `uv` |
| 作るもの | ① ノード `bag_recorder`（コンテナ）② 解析ツール `tools/bag_reader.py`・`tools/report.py` と、そのテスト（Mac） |
| 前提 | [P26](P26_nav2_python.md) の巡回が動くこと。[P04](P04_launch_logs_bag.md) の `ros2 bag`、[P07](P07_qos.md) の QoS、[P08](P08_service_client.md) のサービス |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P27 |
| 対応する公式チュートリアル | Advanced「Recording a bag from a node (Python)」。解析の部分は公式の範囲外 |

**目的:** 走行を記録し、ROS を起動せずに解析できるようにする。
シミュレータを動かすのは記録のときの 1 回だけで、図や数値は、後から何度でも作り直せる。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、P25・P26 と同じ構成（迷路と Nav2）で 4 地点を巡回させ、条件を満たすノードで録った bag で確かめた
（rosbag2 0.26.11、mcap 1.7.0、mcap-ros2-support 0.7.0、pandas 3.1.2、matplotlib 3.11.2）。
数値は手元では違う。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：どこで何を動かすか](#0-準備どこで何を動かすか)
1. [Step 1 記録の部品を知る](#step-1-記録の部品を知る)
2. [Step 2 bag_recorder を書く](#step-2-bag_recorder-を書く)
3. [Step 3 巡回を記録する](#step-3-巡回を記録する)
4. [Step 4 再生して、わざと失敗する](#step-4-再生してわざと失敗する)
5. [Step 5 Mac で bag を読む](#step-5-mac-で-bag-を読む)
6. [Step 6 図と平均速度を出す](#step-6-図と平均速度を出す)
7. [Step 7 時計を間違えた bag を比べる](#step-7-時計を間違えた-bag-を比べる)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：どこで何を動かすか

```mermaid
flowchart LR
    subgraph C["コンテナ（ROS 2）"]
        SIM["シミュレータと Nav2"]
        REC["bag_recorder"]
    end
    BAG["ros2_ws/bags/日時/<br/>（.mcap と metadata.yaml）"]
    subgraph M["Mac（ROS なし）"]
        RD["tools/bag_reader.py"]
        RP["tools/report.py"]
    end
    SIM -->|"/odom・/cmd_vel・/scan・TF"| REC
    REC --> BAG
    BAG --> RD
    RD -->|"表（DataFrame）"| RP
    RP --> OUT["図と平均速度"]
classDef default fill:#000,stroke:#fff,color:#fff
class SIM,REC,BAG,RD,RP,OUT default
style C fill:#1a1a1a,stroke:#fff,color:#fff
style M fill:#1a1a1a,stroke:#fff,color:#fff
```

`ros2_ws/` は Mac とコンテナで同じフォルダなので、コンテナで録った bag は、そのまま Mac から読める。
**2 つの世界をつなぐのは、ファイルだけ**である（[セットアップガイド 8.3](../docs/setup_guide.md#83-ros-依存--非依存の分離方針)）。

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | シミュレータ |
| **ターミナル B** | Mac で `./scripts/sh.sh` | Nav2 |
| **ターミナル C** | Mac で `./scripts/sh.sh` | `bag_recorder` |
| **ターミナル D** | Mac で `./scripts/sh.sh` | ビルド・巡回・確認のコマンド |
| **Mac のターミナル** | そのまま使う | 解析（Step 5 から）。`sim_ros2_v1` のフォルダで打つ |

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

---

## Step 1 記録の部品を知る

P04 では `ros2 bag record` をキーボードで止めた。今度は、**ノードが自分で bag を書く**。
こうすると、「巡回の間だけ録る」のように、プログラムから開始と停止を決められる。

`rosbag2_py` は、bag を書くための Python の部品である。書く側の流れは、3 つしかない。

| 順 | 何をするか | 使うもの |
|:-:|---|---|
| 1 | 保存先を開く | `SequentialWriter` の `open(StorageOptions, ConverterOptions)` |
| 2 | トピックを登録する | `create_topic(TopicMetadata)`。1 つのトピックにつき 1 回 |
| 3 | 届くたびに書く | `write(トピック名, バイト列, 時刻)`。時刻は**ナノ秒の整数** |

終わったら `close()` する。

**3 番目の「時刻」は、自分で渡す。** bag は、メッセージの中身のほかに「いつ届いたか」を 1 件ごとに持っていて、
これを**記録時刻**と呼ぶ。`/cmd_vel`（`Twist`）には `header` が無いので、いつの指令だったかを知る手がかりは、記録時刻だけになる。

---

## Step 2 bag_recorder を書く

### 2.1 条件

`sim_nodes_py` に、実行名もノード名も `bag_recorder` のノードを作る。

| # | 条件 |
|:-:|---|
| 1 | サービス `~/start` と `~/stop`（型は `std_srvs/srv/Trigger`）を持つ。起動しただけでは録らない |
| 2 | パラメータ `output_dir`（既定 `/workspace/ros2_ws/bags`）の下に、**日時の名前**のフォルダを作って録る。例: `20270101_101530` |
| 3 | 形式は `mcap` |
| 4 | 下の 5 つのトピックを録る |
| 5 | 記録時刻は、**ノードの時計**（`self.get_clock().now()`）の値 |
| 6 | `~/start` の返事の `message` に保存先、`~/stop` の返事には保存先と、トピックごとの件数を入れる |
| 7 | 録っているときの `~/start` と、録っていないときの `~/stop` は、`success` を偽にして断る |
| 8 | 録っている途中で `Ctrl+C` を押されても、`close()` してから終わる |

| トピック | 型 | 購読の QoS | 使い道 |
|---|---|---|---|
| `/odom` | `nav_msgs/msg/Odometry` | RELIABLE | 軌跡と、実際の速度 |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | RELIABLE | 指令の速度 |
| `/scan` | `sensor_msgs/msg/LaserScan` | BEST_EFFORT | 再生して見直す |
| `/tf` | `tf2_msgs/msg/TFMessage` | RELIABLE | 再生して見直す |
| `/tf_static` | `tf2_msgs/msg/TFMessage` | RELIABLE ＋ **TRANSIENT_LOCAL** | 再生して見直す |

`package.xml` には、`rosbag2_py`・`std_srvs`・`tf2_msgs` など、使うパッケージを `exec_depend` で足す。

### 2.2 使う API

| API | 役割 |
|---|---|
| `rosbag2_py.StorageOptions(uri=..., storage_id='mcap')` | 保存先と形式。`uri` のフォルダは、**まだ無い**名前にする |
| `rosbag2_py.ConverterOptions('cdr', 'cdr')` | 変換しない、という指定。`cdr` は ROS 2 が通信で使うバイト列の形 |
| `rosbag2_py.TopicMetadata(id=..., name=..., type=..., serialization_format='cdr')` | 登録するトピック。`id` は 0 からの番号 |
| `self.create_subscription(..., raw=True)` | コールバックに、メッセージではなく**バイト列のまま**渡す |
| `self.get_clock().now().nanoseconds` | 記録時刻 |
| `self.destroy_subscription(...)` | 購読をやめる |

`raw=True` を使うと、中身をいったん Python のオブジェクトにして、またバイト列へ戻す手間が要らない。

<details>
<summary>ヒント 1：購読はいつ作るか</summary>

`/tf_static` は、`robot_state_publisher` が起動したときに**1 回だけ**配られる。
`__init__` で購読すると、録り始める前に届いてしまい、捨てることになる。

**`~/start` の中で購読を作り、`~/stop` の中で壊す**と、この問題は起きない。TRANSIENT_LOCAL の購読は、
後から始めても、保管されている 1 件を受け取れるからである（P07）。

</details>

<details>
<summary>ヒント 2：5 つのトピックを 1 つのコールバックで受ける</summary>

トピック名・型の文字列・型のクラスを並べた表（辞書）を用意し、`for` で回す。
コールバックには「どのトピックか」も要るので、`lambda` で名前を添える。

`for` の中の `lambda` は、**引数の既定値**で名前を固定する（`lambda msg, name=name: ...`）。
固定しないと、全部が最後のトピック名になる。

</details>

<details>
<summary>ヒント 3：状態の持ち方</summary>

- `self.writer` を `None` にしておき、`None` かどうかで「録っているか」を判断する（条件 7）
- 購読を壊す → `close()` → `None` に戻す、をまとめた関数を 1 つ作り、`~/stop` と `Ctrl+C` の両方から呼ぶ（条件 8）
- 保存先の親フォルダは、`os.makedirs(..., exist_ok=True)` で作っておく

</details>

### 2.3 ビルドして、短く試す

`setup.py` の `entry_points` に足し、**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

```bash
source install/setup.bash
```

**ターミナル A** で、シミュレータを動かす。

```bash
ros2 launch sim_gazebo sim.launch.py world:=maze gui:=false
```

**ターミナル C** で、レコーダを動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py bag_recorder --ros-args -p use_sim_time:=true
```

**ターミナル D** で始め、数秒待って止める。

```bash
ros2 service call /bag_recorder/start std_srvs/srv/Trigger
```

```bash
ros2 service call /bag_recorder/stop std_srvs/srv/Trigger
```

**期待される結果（ターミナル D、2 回目。件数は時間で変わる）**

```
std_srvs.srv.Trigger_Response(success=True, message="/workspace/ros2_ws/bags/... {'/odom': 137, '/cmd_vel': 0, '/scan': 46, '/tf': 230, '/tf_static': 1}")
```

- `/cmd_vel` が 0 なのは、誰も指令を出していないから。正しい
- **`/tf_static` は 1 で正しい。** 0 なら、QoS かヒント 1 を見直す

---

## Step 3 巡回を記録する

**ターミナル A** のシミュレータを起動し直してから、**ターミナル B** で、P25 の Nav2 を動かす。
**ターミナル C** の `bag_recorder` も起動し直す（P20 Step 7）。

```bash
ros2 launch sim_navigation navigation.launch.py rviz:=false
```

**ターミナル D** で、記録を始めてから、P26 の巡回を動かす。

```bash
ros2 service call /bag_recorder/start std_srvs/srv/Trigger
```

```bash
ros2 run sim_nodes_py patrol --ros-args -p use_sim_time:=true
```

4 地点を回って戻ってきたら、止める。

```bash
ros2 service call /bag_recorder/stop std_srvs/srv/Trigger
```

**ターミナル D** で、中身を見る。フォルダの名前は、`~/stop` の返事に出たものにする。

```bash
ros2 bag info bags/20270101_101530
```

**期待される結果（主要な行。検証で 65.7 秒録ったときの例）**

```
Storage id:        mcap
Duration:          65.693000000s
Start:             Jan  1 1970 00:00:18.037000000 (18.037000000)
Topic information: Topic: /cmd_vel | Type: geometry_msgs/msg/Twist | Count: 1384 | Serialization Format: cdr
                   Topic: /odom | Type: nav_msgs/msg/Odometry | Count: 1932 | Serialization Format: cdr
                   Topic: /tf_static | Type: tf2_msgs/msg/TFMessage | Count: 1 | Serialization Format: cdr
```

**`Start` が 1970 年なのは、誤りではない。** `use_sim_time:=true` で録ったので、記録時刻が「シミュレーションの 18 秒」になっている。
今日の日付が出たら、`use_sim_time` を付け忘れている（Step 7 で、何が困るかを見る）。

`bags/` は `.gitignore` に入っているので、Git には入らない。

> 💡 1 分の巡回で、大きさは 4 MB ほどだった。大半は `/scan` と `/tf` である。
> カメラの画像を足すと桁が変わる。**録るトピックは、使い道のあるものだけにする。**

---

## Step 4 再生して、わざと失敗する

**ターミナル A・B・C を `Ctrl+C` で止める。** シミュレータが動いたままだと、本物の `/odom` と再生した `/odom` が混ざる。

### 4.1 正しい bag を再生する

**ターミナル A** で再生する。

```bash
ros2 bag play bags/20270101_101530
```

**ターミナル B** で、`odom` から LiDAR までの位置を見る。

```bash
ros2 run tf2_ros tf2_echo odom lidar_link
```

**期待される結果:** 最初に `Waiting for transform` が出ることがあるが、すぐに `Translation` と `Rotation` が出て、変わり続ける。

**ターミナル C** で `rviz2` を開き、`Fixed Frame` を `odom` にして、`TF` と `LaserScan`（`Topic` を `/scan`）を足すと、
シミュレータが無いのに、走行を見直せる。

### 4.2 `/tf_static` を録り忘れる

`bag_recorder` の表から `/tf_static` の行を外す（`#` を付ける）。Step 2.3 と同じように、シミュレータだけを動かして 10 秒ほど録り、
シミュレータとレコーダを止めてから再生する。

**ターミナル B** で、もう一度打つ。

```bash
ros2 run tf2_ros tf2_echo odom lidar_link
```

**期待される結果:** 何秒待っても、次の行が続く。

```
[INFO] [...] [tf2_echo]: Waiting for transform odom ->  lidar_link: Invalid frame ID "lidar_link" passed to canTransform argument source_frame - frame does not exist
```

**ブラウザの RViz2** では、`LaserScan` の点が 1 つも出ない。RViz2 を起動したターミナルに、次の行が出る。

```
[INFO] [...] [rviz]: Message Filter dropping message: frame 'lidar_link' at time 16.800 for reason 'discarding message because the queue is full'
```

`/scan` は流れている。しかし「`lidar_link` が車体のどこに付いているか」が bag に無いので、置き場所を決められない。
`odom → base_footprint` は `/tf` に入っているが、固定の関節（`base_link`・`lidar_link` など）は、すべて `/tf_static` にある（P16）。

**録り直せない走行だと、取り返しがつかない。** 解析に使わなくても、`/tf` と `/tf_static` は必ず録る。

外した行を元に戻す。

### 4.3 録ってあるのに届かない

`/tf_static` を録っても、もう 1 つ落とし穴がある。4.1 の bag で試し、4.2 と同じ症状になった人は、これである。

再生する側は、**bag に書いてある QoS で配る**。`create_topic` で何も書かなければ、ふつうの VOLATILE で配られる。
一方、TF を受け取る側は `/tf_static` を TRANSIENT_LOCAL で待っているので、組み合わせが合わない（P07）。

```
[WARN] [...] [rosbag2_player]: New subscription discovered on topic '/tf_static', requesting incompatible QoS. No messages will be sent to it. Last incompatible policy: DURABILITY_QOS_POLICY
```

`TopicMetadata` の `offered_qos_profiles` に、`/tf_static` だけ、TRANSIENT_LOCAL の QoS を 1 つ入れたリストを渡す。

<details>
<summary>ヒント：渡す QoS の作り方</summary>

`rclpy` の `QoSProfile` ではなく、`rosbag2_py` のほうの QoS を使う。`from rosbag2_py._storage import QoS` で取り込み、
`QoS(1)` に `.transient_local()` を付ける。

名前が `_` で始まる場所にあるのは、公開の部品として整えられていないためである（0.26.11 の時点）。

</details>

直した後の `ros2 bag play` で、**ターミナル B** から確かめる。

```bash
ros2 topic info -v /tf_static
```

**期待される結果:** 配信側の `Durability` が `TRANSIENT_LOCAL`。

### 4.4 途中から再生する

```bash
ros2 bag play bags/20270101_101530 --start-offset 5
```

**期待される結果:** 正しい bag でも、`tf2_echo` は 4.2 と同じ `Waiting for transform` のままになる。

`/tf_static` は、bag の**先頭に 1 件だけ**入っている。最初の 5 秒を飛ばすと、それも飛ばされる。
途中を見たいときは、頭から再生して、`-r 5`（5 倍速）などで早送りする。

---

## Step 5 Mac で bag を読む

ここからは **Mac** で行う。コンテナは止めていてよい。

### 5.1 部品を入れる

`pyproject.toml` の `dependencies` は、まだ空である。**Mac のターミナル**で足す。

```bash
uv add mcap mcap-ros2-support pandas matplotlib
```

```bash
uv add --dev pytest
```

**期待される結果:** `pyproject.toml` に名前が並び、`uv.lock` ができる。`uv.lock` は「どの版を入れたか」の記録なので、Git に入れる。

| 部品 | 役割 |
|---|---|
| `mcap` | MCAP のファイルを読む |
| `mcap-ros2-support` | 中の ROS 2 のメッセージを、Python のオブジェクトに直す |
| `pandas` | 読んだものを表にする |
| `matplotlib` | 図にする |

**ROS 2 も、メッセージのパッケージも要らない。** MCAP のファイルは、メッセージの定義（どんな項目があるか）を自分の中に持っているからである。
P10 で作った自分の型も、同じ理由で読める。

### 5.2 条件

`tools/bag_reader.py` を作る。**`rclpy` も `rosbag2_py` も import しない。**

| # | 条件 |
|:-:|---|
| 1 | bag のフォルダを受け取り、中の `.mcap` を見つける。無ければ、場所を含めたエラーにする |
| 2 | `read_odom(path)` は、列が `t`・`stamp`・`x`・`y`・`v`・`w` の DataFrame を返す |
| 3 | `read_cmd_vel(path)` は、列が `t`・`v`・`w` の DataFrame を返す |
| 4 | `t` は記録時刻、`stamp` は `header.stamp`。どちらも秒（小数） |

`v` は前後の速度（`linear.x`）、`w` は回る速さ（`angular.z`）である。

| API | 役割 |
|---|---|
| `mcap.reader.make_reader(ファイル, decoder_factories=[...])` | 読む側を作る。ファイルは `'rb'` で開く |
| `mcap_ros2.decoder.DecoderFactory()` | 上の `decoder_factories` に渡す |
| `reader.iter_decoded_messages(topics=[...])` | 1 件ずつ、`(schema, channel, message, ros_msg)` の 4 つ組で返す |

`message.log_time` が記録時刻（ナノ秒）、`ros_msg` が中身である。`ros_msg.pose.pose.position.x` のように、ノードの中と同じ書き方で読める。

<details>
<summary>ヒント：重なる部分をまとめる</summary>

2 つの関数は、「トピック名を渡すと、`(t, ros_msg)` を 1 件ずつ返す」関数を土台にすると短くなる。
`yield` を使うと、ファイルを開いたまま 1 件ずつ渡せる。

表は、`pandas.DataFrame(行のリスト, columns=[...])` で作る。`columns` を渡しておくと、**0 件のときも列の名前が残る**。

</details>

`tools/__init__.py`（空でよい）も置く。

### 5.3 確かめる

**Mac のターミナル**で、`sim_ros2_v1` のフォルダから打つ。

```bash
uv run python -c "from tools.bag_reader import read_odom; print(read_odom('ros2_ws/bags/20270101_101530'))"
```

**期待される結果:** 表が出て、行の数が、`ros2 bag info` の `/odom` の `Count` と同じになる。

`t` と `stamp` を比べる。検証の bag では、差の中央値が 0、最大でも 0.01 秒だった。
**どちらもシミュレーション時間なので、並べられる。** Step 7 では、これが崩れる。

---

## Step 6 図と平均速度を出す

### 6.1 計算の条件

`tools/report.py` に、まず**計算だけの関数**を書く。引数は DataFrame で、ファイルは触らない（P18 と同じ考え方）。

| 関数 | 返すもの |
|---|---|
| `path_length(odom)` | 走った距離。となり合う点の間の長さの合計 |
| `average_speed(odom)` | 距離 ÷ **全体の時間** |
| `moving_speed(odom, threshold=0.01)` | 距離 ÷ **動いていた時間**（`v` の絶対値が `threshold` より大きい間） |

データが 1 件以下のときや、一度も動いていないときは、0 で割らずに `0.0` を返す。

<details>
<summary>ヒント</summary>

`odom['x'].diff()` で、1 つ前の行との差が並ぶ。先頭は値が無い（`NaN`）が、`.sum()` は `NaN` を飛ばす。
距離は `numpy.hypot(dx, dy)` で出せる。

動いていた時間は、時刻の差のうち、条件に合う行だけを足す。

</details>

### 6.2 平均速度は 1 つに決まらない

検証の bag（4 地点の巡回、65.7 秒）では、次のようになった。

| 求め方 | 値 |
|---|---|
| 距離 ÷ 全体の時間 | 16.73 m ÷ 65.7 s = **0.255 m/s** |
| 距離 ÷ 動いていた時間 | 16.73 m ÷ 54.1 s = **0.309 m/s** |
| `v` の列の平均 | 0.227 m/s |

- 上の 2 つの差は、**地点で止まっていた時間と、録り始めてから走り出すまでの時間**である。
  録り方で変わるのは「全体の時間」のほうなので、走りの良し悪しを比べるなら「動いていた時間」を使う
- 3 つ目が小さいのは、**後ろに下がると `v` が負になる**からである。Nav2 は、狭い所で向きを変えるときに下がることがある
- 「動いている」とみなす境目でも変わる。`threshold` を 0.1 にすると、同じ bag で 0.391 m/s になった

**平均速度を人に見せるときは、どの求め方かも書く。**

### 6.3 図とコマンド

| # | 条件 |
|:-:|---|
| 1 | `--bag` と `--out` を受け取り、`--out` のフォルダを作って図を 2 枚保存する |
| 2 | `path.png`：軌跡。**縦と横の縮尺を同じ**にし、始点と終点に印を付ける |
| 3 | `speed.png`：上段に前後の速度、下段に回る速さ。それぞれ `/cmd_vel` と `/odom` を重ね、横軸は**記録の始めからの秒** |
| 4 | 距離・時間と、2 つの平均速度を画面に出す |

<details>
<summary>ヒント</summary>

- 引数は `argparse` で受け取る
- `matplotlib.use('Agg')` を `pyplot` の import より前に書くと、画面を開かずに保存だけできる
- 縮尺を揃えるのは `ax.set_aspect('equal')`。揃えないと、丸く曲がった所がつぶれて見える
- 2 段の図は `plt.subplots(2, 1, sharex=True)`

</details>

> ⚠️ 図の中の文字は英語にする。matplotlib の既定のフォントに日本語は無く、
> `Glyph ... missing from font(s) DejaVu Sans.` の警告が出て、□ になる。

**Mac のターミナル**で動かす。

```bash
uv run python -m tools.report --bag ros2_ws/bags/20270101_101530 --out out/run01
```

**期待される結果:** 数値が出て、`out/run01/` に図が 2 枚できる（`out/` も `.gitignore` に入っている）。

- `path.png`: 迷路の仕切りをよけて曲がる線になる。同じ所を通った行きと帰りは、線が 2 本に分かれる
- `speed.png`: `/cmd_vel` と `/odom` がほぼ重なる。離れている所があれば、指令どおりに動けなかったところである

軌跡は `/odom` から描いているので、**車輪の回転から推測した位置**である（P19 の Step 5.5）。
地図の上の位置を描きたければ、`/tf` の `map → odom` も使うか、`/amcl_pose` を録る。

> **`python tools/report.py` ではなく `python -m tools.report` と打つ。** 前者は、`tools/` の中から探し始めるので、
> `ModuleNotFoundError: No module named 'tools'` になる。

### 6.4 テストを書く

`tests/test_report.py` に、手で作った小さな DataFrame を渡すテストを書く。bag は要らない。

| 与えるもの | 確かめること |
|---|---|
| 1 辺 1 m の正方形を 1 周する 5 点 | `path_length` が 4.0 |
| 1 m/s で 2 秒走り、2 秒止まる | `average_speed` が 0.5、`moving_speed` が 1.0 |
| 1 点だけ | どちらの速度も 0.0。エラーにならない |

小数の比較には `pytest.approx` を使う（P18）。

```bash
uv run python -m pytest tests -q
```

**期待される結果:** すべて `passed`。

<details>
<summary>発展：bag_reader もテストする</summary>

`mcap_ros2.writer.Writer` で、`/cmd_vel` が 1 件だけの小さな bag を `tmp_path` に作って読ませる。
`register_msgdef` に型の名前と定義の文字列を渡し、`write_message` で書き、`finish()` で閉じる。
本物の bag を Git に入れずに済む。

</details>

---

## Step 7 時計を間違えた bag を比べる

`bag_recorder` を、`use_sim_time` を**付けずに**起動して、Step 3 の巡回をもう一度録る。

```bash
ros2 run sim_nodes_py bag_recorder
```

`report` に両方の bag を渡し、数値を比べる。

**期待される結果（検証では、2 つのレコーダで同じ巡回を同時に録った）**

| | `use_sim_time:=true` | 付けない |
|---|---|---|
| `ros2 bag info` の `Start` | 1970 年 | 今日の日付 |
| 距離 | 16.73 m | 16.73 m |
| 動いていた時間 | 54.1 s | **67.1 s** |
| 平均速度（動いていた時間） | 0.309 m/s | **0.249 m/s** |

同じ走りなのに、**2 割も遅く見える**。このときの検証では、Mac が忙しく、シミュレーションが実際の時間より遅く進んでいた。
実時間で録った bag には、「ロボットの速さ」と「Mac の忙しさ」が混ざる。
リアルタイムファクタが 1.0 のままなら、差は出ない。だからこそ、**ふだんは気づかない**。

もう 1 つ、`t` と `stamp` も見比べる。`stamp` は Gazebo が付けるので 18 秒のような値、`t` は 17 億台の値になり、引き算できない。
`/odom` は `stamp` で救えるが、**`/cmd_vel` には `header` が無いので、後から直せない**。

終わったら、すべてのターミナルを `Ctrl+C` で止める。要らない bag は、名前を確かめて 1 つずつ消す。

---

## 到達確認

P26 の巡回を記録し、走行軌跡のグラフと平均速度が出力でき、次の 5 問に答えられれば、P27 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. bag に `/scan` は入っているのに、再生しても RViz2 に点が出ない。まず何を確かめるか。
2. `/tf_static` の購読を `__init__` で作ると、なぜ録り逃すことがあるか。TRANSIENT_LOCAL にすれば必ず録れるか。
3. Mac に ROS 2 が無いのに、`Odometry` の中身を読めるのはなぜか。
4. 同じ巡回の平均速度が、人によって 0.26 m/s だったり 0.31 m/s だったりした。考えられる理由を 1 つ挙げよ。
5. `/odom` と `/cmd_vel` を 1 枚の図に重ねるとき、横軸に `header.stamp` ではなく記録時刻を使うのはなぜか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `/tf_static` の件数が 0 | 購読が VOLATILE | TRANSIENT_LOCAL にする（2.1） |
| `/scan` の件数が 0 | QoS が合わないか、シミュレータが動いていない | `ros2 topic hz /scan` を先に見る |
| どのトピックも、件数が最後のトピックに集まる | `for` の中の `lambda` が、名前を固定していない | ヒント 2 |
| `Could not find metadata in bag directory` | `close()` する前に、強制終了された。検証では、中の `.mcap` も 0 バイトだった | 録り直す。条件 8 を満たしているか確かめる |
| `ros2 service call` が `waiting for service` のまま | レコーダが動いていないか、名前が違う | `ros2 service list` で見る |
| 再生したら、シミュレータのロボットが動いた | bag の `/cmd_vel` も流れている | 再生の前にシミュレータを止める |
| `No module named 'tools'` | `-m` を付けていないか、別のフォルダで打っている | `sim_ros2_v1` のフォルダで `python -m ...` |
| `no .mcap in ...`（自分で書いたエラー） | フォルダの名前が違う | `ls ros2_ws/bags` |
| `ros2 bag info` の `Start` が今日の日付 | `use_sim_time` を付け忘れた | Step 7。録り直す |
| 図の日本語が □ になる | フォントに日本語が無い | 英語にする |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `ros2 bag info` で、`/tf` と `/tf_static` が入っているか（件数が 0 でないか）を見る。入っていれば、再生中に
   `ros2 topic info -v /tf_static` で、配信側が TRANSIENT_LOCAL かを見る。
2. `/tf_static` は 1 回しか配られず、録り始める前に届くと、書き込む先が無いからである。TRANSIENT_LOCAL にしても、
   購読を作った時点で届いてしまうので、足りない。録り始めるときに購読を作るか、届いたものを取っておいて、開始時に書く。
3. MCAP のファイルが、メッセージの定義を中に持っているから。
4. 止まっていた時間を含めるかどうか、「動いている」とみなす境目、実時間で録ったかどうか、のどれか。
5. `/cmd_vel` に `header` が無いから。両方が持っているのは、記録時刻だけである。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす `bag_recorder` を、本プロジェクトと同じイメージの検証用コンテナで動かし、迷路（`gui:=false`）と Nav2（既定の設定）で 4 地点を巡回させて録った。巡回は P26 の `patrol` ではなく、同じ API を使う検証用のスクリプトで行った。Step 1〜4 の件数・警告・`/tf_static` を録り忘れたとき・QoS を書かないとき・`--start-offset` のとき・強制終了したときの動き、Step 5〜7 の数値と図は実測（Mac 側は Python 3.13、ROS なし）。コードは載せない方針のため省略。正しい bag と録り忘れた bag を RViz2 で再生した画面は、別の仮想画面を撮って確認した。自分の型は、検証用に作った型の bag を Mac で読んで確認した。ブラウザ（noVNC）と PyCharm での操作、`uv add --dev pytest` の実行（検証では手元にある pytest を使った）は未確認 |
| 2027-01-01 | P26 の条件を満たす `patrol` の巡回（P25 の 5.1 の設定）を `bag_recorder` で録り、Mac で `tools.report` にかけて、数値と図 2 枚が出ることを確認。Step 3 の Nav2 の起動に `rviz:=false` を付けた |
