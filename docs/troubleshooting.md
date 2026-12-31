# トラブルシューティング

ROS 2 学習中に高頻度で遭遇する問題と、その切り分け手順。
**症状から引ける形**で構成している。

---

## 目次

1. [症状別インデックス](#1-症状別インデックス)
2. [切り分けの基本手順](#2-切り分けの基本手順)
3. [Mac / Apple Silicon 固有](#3-mac--apple-silicon-固有)
4. [DDS・ネットワーク](#4-ddsネットワーク)
5. [ビルド・インターフェース](#5-ビルドインターフェース)
6. [Gazebo](#6-gazebo)
7. [GUI 表示](#7-gui-表示)

---

## 1. 症状別インデックス

| 症状 | 最も可能性が高い原因 | 参照 |
|---|---|---|
| `Package 'xxx' not found` / ノードが見つからない | `source install/setup.bash` を忘れている | [5.1](#51-source-忘れ) |
| `echo` では見えるのに、自分のノードには届かない | **QoS 不一致** | [4.1](#41-qos-不一致) |
| トピックは `list` に出るのに `echo` で何も来ない | 送る側がいない / 送っていない（QoS ではない） | [4.1](#41-qos-不一致) |
| `talker` は動くが `listener` が受け取らない | DDS / ネットワーク設定 | [4.2](#42-ノード同士が見えない) |
| `.msg` を変更したのに古い型が使われる | ビルドキャッシュ | [5.2](#52-インターフェース変更が反映されない) |
| `colcon build` が途中で固まる / OOM | 並列数過多 | [5.3](#53-ビルドが固まる--メモリ不足) |
| Gazebo が真っ黒 / 起動しない | GPU 非対応 / GUI 設定 | [6.1](#61-gazebo-が真っ黒--起動しない) |
| `ign gazebo: command not found` | Humble 世代の記事を見ている | [6.2](#62-ign-gazebo-が見つからない) |
| ブラウザで noVNC は開くが、接続できない / 画面が出ない | コンテナ内の Xvfb が起動していない | [7.6](#76-novnc-は開くが画面が出ない) |
| RViz2 / rqt のウィンドウが出ない | GUI 表示方式の設定 | [7.1](#71-gui-ウィンドウが表示されない) |
| 動きがカクつく / 反応が遅い | **仕様**（CPU 実行） | [3.2](#32-リアルタイムファクタが-10-に届かない) |
| `Lookup would require extrapolation into the past` | TF の時刻ずれ | [4.4](#44-tf-の変換が見つからない) |
| Nav2 が動き出さない / `Aborting bringup` | 60 秒以内に初期位置を教えていない | [6.5](#65-nav2-が動き出さない) |
| PyCharm で `rclpy` が赤線になる | インタプリタパス未設定 | [3.3](#33-pycharm-で-rclpy-が解決されない) |
| `[学習計画 2.3](...)` などのリンク（別ファイルの見出し宛て）が PyCharm のプレビューで「移動先のヘッダーが見つかりません」 | PyCharm のバグ（日本語の見出し名を読めない） | [3.5](#35-pycharm-のプレビューで別ファイルの見出しへジャンプしない) |
| `./scripts/sh.sh: No such file or directory` | コンテナ内で実行している | [5.5](#55-scripts-のスクリプトが見つからない) |
| `zsh: command not found: ros2` | Mac（ホスト）側で実行している | [5.6](#56-ros2-コマンドが見つからない) |
| `ports are not available` / `address already in use` | ホスト側のポートを他のアプリが使っている | [7.4](#74-起動時にポートが使えない) |
| `pull access denied for sim_ros2_v1` | イメージ未作成のまま `up` した（実害なし） | [7.5](#75-pull-access-denied-と表示される) |

---

## 2. 切り分けの基本手順

問題が起きたら、**上から順に**確認する。原因の 8 割はここで判明する。

```mermaid
flowchart TB
    A["1. source したか"] --> B["2. ros2 doctor は通るか"]
    B --> C["3. ros2 node list にノードは出るか"]
    C --> D["4. ros2 topic list にトピックは出るか"]
    D --> E["5. ros2 topic info -v で QoS は一致するか"]
    E --> F["6. rqt_graph で接続されているか"]
    F --> G["7. ros2 topic hz でデータは流れているか"]
classDef default fill:#000,stroke:#fff,color:#fff
class A,B,C,D,E,F,G default
```

```bash
source /opt/ros/jazzy/setup.bash
source /workspace/ros2_ws/install/setup.bash
ros2 doctor
ros2 node list
ros2 topic list
ros2 topic info <topic> --verbose
ros2 topic hz <topic>
```

> **エラーメッセージを読まずに設定を変えない。** ROS 2 は「無言で繋がらない」ことが多い分、
> エラーが出ているときはその内容がほぼ正しい手がかりになる。

---

## 3. Mac / Apple Silicon 固有

### 3.1 ホストに ROS 2 を入れようとして失敗する

**macOS 向けの ROS 2 バイナリは実質提供されていない。**
公式のインストール手順にある macOS 版はソースビルド（experimental）であり、
Apple Silicon では依存解決が非常に困難。

**対処:** ホストへのインストールは試みない。すべて Docker コンテナ内で行う
（[セットアップガイド STEP 1](setup_guide.md#3-step-1-docker-環境の構築)）。

### 3.2 リアルタイムファクタが 1.0 に届かない

**これは不具合ではない。** Docker コンテナから Mac の GPU は利用できないため、
Gazebo の物理演算・描画は CPU 実行になる。

| 状況 | 目安 |
|---|---|
| turtlesim・基本ノード | 1.0 |
| Gazebo 単純ワールド | 0.7〜1.0 |
| Gazebo + SLAM | 0.4〜0.7 |
| Gazebo + Nav2 + SLAM | 0.2〜0.5 |

**対処（改善は可能）**

1. Gazebo をヘッドレス起動する（`gui:=false`）
2. 可視化を Foxglove に寄せる
3. Docker Desktop の割り当て CPU / メモリを増やす
4. ワールドを単純化する（不要なモデル・光源を減らす）

### 3.3 PyCharm で rclpy が解決されない

Docker インタプリタを設定しても、ROS 2 の Python パッケージは
標準の site-packages に無いため補完が効かない。

**対処:** `Show Interpreter Paths` に次を追加する。

```
/opt/ros/jazzy/lib/python3.12/site-packages
/opt/ros/jazzy/local/lib/python3.12/dist-packages
/workspace/ros2_ws/install/<パッケージ名>/lib/python3.12/site-packages
```

詳細は [セットアップガイド STEP 4](setup_guide.md#6-step-4-開発環境の整備pycharm-professional)。

### 3.4 コンテナのビルドが極端に遅い

Docker Desktop のファイル共有方式が原因のことがある。

**対処**

- `build/` `install/` `log/` を**名前付きボリューム**に置く（ホスト共有しない）
- Docker Desktop の `VirtioFS` を有効にする
- 割り当てメモリを 8GB 以上にする

### 3.5 PyCharm のプレビューで別ファイルの見出しへジャンプしない

**症状:** PyCharm の Markdown プレビューで、`[学習計画 2.3](docs/learning_plan.md#23-評価で分かったこと)`
のような「別ファイルの見出し」宛てのリンクを押すと、「移動先のヘッダーが見つかりません」と出て移動しない。
ファイルだけを指すリンク（`[lessons/](lessons/README.md)` など）は開ける。

**原因:** PyCharm のバグ（JetBrains の課題番号 IJPL-253406）。プレビューはリンク先の見出し名を
URL の形（`23-%E8%A9%95...`）のまま探すため、日本語を含む見出しが見つからない。
文書側の誤りではない。GitHub 上ではジャンプする。

- 修正は 2026-10-19 に IntelliJ 本体へ入ったが、2026.3 系のブランチには入っていない（2026-11-27 に JetBrains の公開ソースで確認）。
- 見出しに英数字の ID（`<a id="sec-2-3"></a>`）を埋め込んでも直らない。PyCharm は見出しの文字からしか ID を作らず、
  タグの文字まで ID に混ざってかえって合わなくなる（2026-11-27 に試して取り消した）。

**対処（PyCharm が直るまで）**

- 同じファイルの中のリンク（README の目次など）は、プレビューでもジャンプする。
- 別ファイルの見出しへは、**エディタ側（ソース表示）でリンクを ⌘ を押しながらクリック**する。
  エディタのリンク解決は URL の形を通らないため、見出しへ移動できる。
- GitHub のページで読む。

上の 2 つは PyCharm のソースを読んでの判断で、実機ではまだ確かめていない。

---

## 4. DDS・ネットワーク

### 4.1 QoS 不一致

**症状:** `ros2 topic list` にトピックが出て、`ros2 topic echo` ではデータも見えるのに、
**自分のノードには届かない**。ノードはエラーで止まらず、そのまま動き続ける。

**手がかり:** 配信側・購読側の両方のノードが、起動して相手を見つけたときに**警告を 1 回だけ**出す。
最後の `RELIABILITY` や `DURABILITY` が、合わなかった設定の名前である。

```
[WARN] [...] [qos_subscriber]: New publisher discovered on topic 'qos_test', offering incompatible QoS. No messages will be received from it. Last incompatible policy: RELIABILITY
```

ログに埋もれたり、`--log-level error` で消していたりすると、**無言で何も起きない**ように見える。

**原因:** 配信側と購読側の QoS が非互換。特に次の 2 パターン。

| 配信側 | 購読側 | 結果 |
|---|---|---|
| `BEST_EFFORT` | `RELIABLE` | ❌ 繋がらない |
| `VOLATILE` | `TRANSIENT_LOCAL` | ❌ 繋がらない |

**確認**

```bash
ros2 topic info /scan --verbose
```

出力の publisher / subscriber それぞれの `QoS profile` を突き合わせる。

> ⚠️ **`echo` で見えることは、QoS が合っている証拠にならない。** `ros2 topic echo` は、送る側の QoS に
> **自分のほうを合わせる**ので、不一致があってもデータが見える。
> 自分のノードと同じ条件で試すには、`--qos-reliability reliable` などを付ける。
>
> 逆に、何も付けない `echo` でデータが来ないときは、QoS ではない。`ros2 topic info <トピック>` の
> `Publisher count` を見る。0 なら送る側がいない（受け取る側だけでも `list` には出る）。
> 1 以上なら、送る側がまだ何も送っていないか、通信そのものが通っていない（[4.2](#42-ノード同士が見えない)）。

**対処:** 購読側の QoS を配信側に合わせる。センサ系は `BEST_EFFORT` が標準。

```python
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

qos = QoSProfile(
    reliability=ReliabilityPolicy.BEST_EFFORT,
    history=HistoryPolicy.KEEP_LAST,
    depth=5,
)
self.create_subscription(LaserScan, '/scan', self.cb, qos)
```

詳細は [`ros2_essentials.md` 3章](ros2_essentials.md#3-qos-の考え方)。
わざと起こして直す手順は [P07](../lessons/P07_qos.md) にある。

### 4.2 ノード同士が見えない

**症状:** `talker` は動くが `listener` が何も受け取らない。`ros2 node list` に片方しか出ない。

**確認**

```bash
echo $ROS_DOMAIN_ID          # 全ターミナルで同じ値か
echo $ROS_AUTOMATIC_DISCOVERY_RANGE   # Jazzy ではこちら（ROS_LOCALHOST_ONLY は非推奨）
echo $RMW_IMPLEMENTATION     # 全ノードで同じ実装か
```

**原因と対処**

| 原因 | 対処 |
|---|---|
| ターミナルごとに `ROS_DOMAIN_ID` が違う | `entrypoint.sh` / `.bashrc` で統一 |
| RMW 実装が混在している | 全ノードで同じ `RMW_IMPLEMENTATION` を使う |
| コンテナを分けている | **ROS ノードは 1 コンテナに集約する**（セットアップガイド 3.4 方針1） |
| Docker のブリッジネットワークでマルチキャストが通らない | `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` を設定 |

### 4.3 他人の ROS 2 とノードが混線する

**症状:** 身に覚えのないノードやトピックが `list` に出る。

**原因:** 同一 LAN 上の別マシンの ROS 2 と、同じ `ROS_DOMAIN_ID` で繋がっている。

**対処**

```bash
# Jazzy 推奨（学習用途では常時これでよい）
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export ROS_DOMAIN_ID=42            # 他と重複しない値に変更

# ⚠️ Humble 向けの記事にある ROS_LOCALHOST_ONLY=1 は Jazzy では非推奨。
#    設定しても動くが警告が出る。上の変数に読み替えること。
```

### 4.4 TF の変換が見つからない

**症状**

```
Lookup would require extrapolation into the past
Could not find a connection between 'map' and 'base_link'
```

**原因と対処**

| 原因 | 確認 | 対処 |
|---|---|---|
| そのフレームを配信するノードが起動していない | `ros2 run tf2_tools view_frames` | 該当ノードを起動 |
| フレーム名の typo | `ros2 topic echo /tf --once` | 名前を修正 |
| 時刻が少しだけずれている（1 秒未満） | エラー文の 2 つの時刻を見比べる | `lookup_transform` に `Time()`（＝最新）を渡す |
| 時計が揃っていない（2 つの時刻の**桁がまるで違う**） | `ros2 param get <ノード> use_sim_time` | シミュレーション中は、全ノードの `use_sim_time` を `true` に揃える（[P20](../lessons/P20_sim_time.md)） |
| シミュレーションだけを起動し直し、時刻が 0 に戻った（`TF_OLD_DATA` が続く） | `/clock` の値 | TF を使うノードも起動し直す |
| TF の木が 2 つに分かれている（`Could not find a connection`） | `view_frames` の図 | 親フレームの綴りを直す |
| 静的 TF を後から購読した | `ros2 topic info /tf_static -v` | `/tf_static` は `TRANSIENT_LOCAL` で購読する |

```bash
ros2 run tf2_tools view_frames               # ツリー全体を PDF 出力
ros2 run tf2_ros tf2_echo map base_link      # 個別の変換を確認
```

> **エラーが出ないこともある。** `Time()` は、TF の配信が止まっても、最後に届いた古い値を返し続ける。
> 値が変わらないときは、返ってきた変換の `header.stamp` を見る（[P15](../lessons/P15_tf2.md) の Step 6.2）。

---

## 5. ビルド・インターフェース

### 5.1 source 忘れ

**症状**

```
Package 'sim_nodes_py' not found
No executable found
```

**これが ROS 2 で最も多いトラブル。** ビルド後・新しいターミナルを開くたびに
`source` が必要になる。

**対処**

```bash
source /opt/ros/jazzy/setup.bash
source /workspace/ros2_ws/install/setup.bash
```

恒久対処として `entrypoint.sh` / `~/.bashrc` に書いておく（セットアップガイド 3.6）。

### 5.2 インターフェース変更が反映されない

**症状:** `.msg` / `.srv` を変更したのに、古いフィールド構成のまま動く。
または、変更してビルドした後、**エラーも警告も出ないのにデータが届かなくなる**。

**原因:** 動いているノードは、起動したときの古い型を使い続ける。型の中身が違うと、名前が同じでも繋がらない。

**確認:** 送る側と受け取る側の `Topic type hash` を見比べる。違っていれば、これが原因である。

```bash
ros2 topic info -v <トピック>
```

**対処**

```bash
# 1) 型のパッケージをビルドし、その型を使うノードをすべて起動し直す
#    （Python のノードは、これだけで新しい型を使う）
colcon build --symlink-install --packages-select <型のパッケージ>

# 2) C++ のノードは型を組み込んでビルドするので、使う側も再ビルドする
colcon build --symlink-install --packages-up-to <使う側のパッケージ>

# 3) それでも直らない場合はフルビルド
rm -rf build install log
colcon build --symlink-install
source install/setup.bash
```

生成された Python 型は `install/<pkg>/lib/python3.12/site-packages/` に置かれる。
PyCharm の補完も、ここを Interpreter Paths に追加しないと更新されない。

### 5.3 ビルドが固まる / メモリ不足

**症状:** `colcon build` が応答しなくなる、コンテナが落ちる。

**対処**

```bash
colcon build --parallel-workers 2      # 並列数を下げる
colcon build --packages-select <pkg>   # 対象を絞る
```

Docker Desktop の割り当てメモリを 8GB 以上にする。

### 5.4 ビルドは通るが実行時に `No module named`

**原因:** `setup.py` の `packages` / `entry_points` の記述漏れ。

**確認:** `setup.py` の `entry_points` に、実行したい関数が登録されているか。

```python
entry_points={
    'console_scripts': [
        'my_node = sim_nodes_py.my_node:main',
    ],
},
```

登録名を変更した場合は `colcon build --packages-select <pkg>` が必要。

### 5.5 scripts のスクリプトが見つからない

**症状**

```
bash: ./scripts/sh.sh: No such file or directory
```

**原因:** コンテナ内で実行している。`scripts/*.sh` は**ホスト（Mac）側で実行する**
ラッパであり、次の 2 点でコンテナ内では動かない。

1. スクリプトの実体は `/workspace/scripts/` にあるが、コンテナの作業ディレクトリは
   `/workspace/ros2_ws` のため、相対パス `./scripts/...` が届かない
2. 中身が `docker compose` コマンドで、コンテナ内に docker CLI が無い

**対処**

```bash
# ホスト（Mac）側で、リポジトリのフォルダに移動してから実行する
./scripts/sh.sh
```

コンテナ内では `ros2` / `colcon` コマンドを直接使う。
`_common.sh` にガードを入れてあるため、誤実行した場合は案内を表示して停止する。

### 5.6 ros2 コマンドが見つからない

**症状**

```
zsh: command not found: ros2
```

**原因:** Mac（ホスト）のターミナルで実行している。ROS 2 は**コンテナの中にだけ**
入っており、Mac には入っていない（セットアップガイド 3.1）。5.5 の逆のパターンである。

**見分け方:** プロンプトを見る。

| プロンプト | 今いる場所 | 使えるもの |
|---|---|---|
| `nakashima_toshio@Mac sim_ros2_v1 %` | Mac | `./scripts/*.sh`、`git`、`docker` |
| `root@ros2:/workspace/ros2_ws#` | コンテナ | `ros2`、`colcon`、`gz` |

**対処**

```bash
# Mac で
./scripts/up.sh      # コンテナが止まっていれば起動
./scripts/sh.sh      # コンテナに入る → プロンプトが root@ros2 に変わる
ros2 doctor          # ここで初めて使える
```

---

## 6. Gazebo

### 6.1 Gazebo が真っ黒 / 起動しない

**原因:** GPU アクセラレーションが使えないこと、または GUI 転送の問題。

**対処（順に試す）**

```bash
# 1) ソフトウェアレンダリングを明示
export LIBGL_ALWAYS_SOFTWARE=1
gz sim -v 4 shapes.sdf

# 2) ヘッドレスで起動し、可視化は Foxglove / RViz2 に任せる
gz sim -v 4 -r -s shapes.sdf
```

### 6.2 ign gazebo が見つからない

**症状**

```
ign: command not found
gazebo: command not found
```

**原因:** Humble 世代（Gazebo Fortress）や Gazebo Classic 向けの記事を見ている。

**対処:** Jazzy が対応する Gazebo は **Harmonic** であり、コマンドは `gz sim`。

| 世代 | コマンド | 対応 ROS 2 |
|---|---|---|
| Gazebo Classic | `gazebo` | 〜Humble（EOL） |
| Ignition / Fortress | `ign gazebo` | Humble（2026年9月 EOL） |
| **Gazebo Harmonic** | **`gz sim`** | **Jazzy（本プロジェクト）** |

詳細は [`humble_jazzy_diff.md`](humble_jazzy_diff.md)。

### 6.3 Gazebo のトピックが ROS 側に見えない

**原因:** `ros_gz_bridge` が起動していない、またはブリッジ設定にそのトピックが無い。

```bash
# Gazebo 側のトピックを確認
gz topic -l

# ROS 側を確認
ros2 topic list

# 手動でブリッジする例
ros2 run ros_gz_bridge parameter_bridge \
  /scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan
```

型のマッピング記法（`@` `[` `]`）は [ros_gz のドキュメント](https://github.com/gazebosim/ros_gz)を参照。

### 6.4 モデルが見つからない

**症状:** `Unable to find model` / ロボットが表示されない。

**対処:** `GZ_SIM_RESOURCE_PATH` にモデルディレクトリが含まれているか確認する。

```bash
echo $GZ_SIM_RESOURCE_PATH
export GZ_SIM_RESOURCE_PATH=/workspace/ros2_ws/src/sim_gazebo/models:$GZ_SIM_RESOURCE_PATH
```

### 6.5 Nav2 が動き出さない

**症状:** RViz2 も地図も出ているのに、目標を与えてもロボットが動かない。

```
[lifecycle_manager_navigation]: Failed to bring up all requested nodes. Aborting bringup.
```

**原因:** 起動してから約 60 秒以内に初期位置を教えなかったため、Nav2 が起動をあきらめた。
この後で初期位置を教えても、動き出さない。

**確認**

```bash
ros2 lifecycle get /bt_navigator      # active [3] なら準備完了
```

**対処:** Nav2 の launch を `Ctrl+C` で止めて起動し直し、60 秒以内に初期位置を教える。シミュレータはそのままでよい。

`active` なのに動かず、`Failed to make progress` が出るときは、`/cmd_vel` の型が合っていないことがある。
`ros2 topic info -v /cmd_vel` で、送る側と受け取る側が `Twist` と `TwistStamped` に分かれていないかを見る。

詳しくは [P25 の手順書](../lessons/P25_nav2.md) を参照する。

---

## 7. GUI 表示

### 7.1 GUI ウィンドウが表示されない

**確認**

```bash
echo $DISPLAY          # コンテナ内で :1 などが設定されているか
xeyes                  # X が生きているかの最小確認
```

**対処**

| 使用方式 | 確認事項 |
|---|---|
| noVNC | `http://localhost:6080` が開くか。ポートが公開されているか |
| Foxglove | `foxglove_bridge` が起動しているか。`ws://localhost:8765` に接続できるか |
| X11（XQuartz） | XQuartz の「ネットワーククライアントからの接続を許可」が有効か |

**推奨:** Apple Silicon では X11 転送は使わず、noVNC を主・Foxglove を副とする
（[セットアップガイド STEP 3](setup_guide.md#5-step-3-gui-をどう見るか)）。

### 7.2 noVNC の画面が小さい / 解像度が合わない

`docker-compose.yml` の Xvfb 起動時の解像度指定を変更する。

```
Xvfb :1 -screen 0 1920x1080x24
```

### 7.3 Foxglove に何も表示されない

| 確認 | 対処 |
|---|---|
| `foxglove_bridge` が起動しているか | `ros2 launch foxglove_bridge foxglove_bridge_launch.xml` |
| ポート 8765 が公開されているか | `docker-compose.yml` の `ports` |
| トピックが実際に流れているか | `ros2 topic hz <topic>` |
| Fixed frame が正しいか | Foxglove の 3D パネル設定で `map` や `base_link` を指定 |

### 7.4 起動時にポートが使えない

**症状**

```
Error response from daemon: ports are not available:
exposing port TCP 0.0.0.0:5900 -> 127.0.0.1:0: listen tcp 0.0.0.0:5900: bind: address already in use
```

**原因:** コンテナが公開しようとしたホスト側のポートを、Mac 上の別のアプリが使っている。

| ポート | よくある使用元 |
|---|---|
| 5900 | macOS の「画面共有」「リモートマネジメント」 |
| 8000 | 他プロジェクトの FastAPI / uvicorn 開発サーバ |
| 5678 | 他の debugpy セッション |
| 6080 | 他の noVNC |
| 9090 | 他の rosbridge / 監視ツールの Prometheus（P28 で公開した後だけ） |

> 2026-10-05 以前の `docker-compose.yml` は 5900 を公開していたため、
> 画面共有が有効な Mac では必ずこのエラーになった。現在は 5900 を公開していない。

**確認**

```bash
# Mac で。どのプロセスが使っているかを表示する
lsof -nP -iTCP:6080 -sTCP:LISTEN
```

`./scripts/up.sh` は起動前にこの確認を自動で行い、別のアプリが使用中なら止まって知らせる
（ただし root 権限で動くプロセスは `lsof` に表示されないことがある）。

**対処:** 使用元のアプリを止めるか、`.env` で番号を変える。

```bash
cp .env.example .env   # 初回のみ
# .env の NOVNC_PORT=6080 を NOVNC_PORT=6081 などに変更
./scripts/up.sh        # ブラウザは http://localhost:6081/vnc.html になる
```

### 7.5 pull access denied と表示される

**症状**

```
! Image sim_ros2_v1:jazzy pull access denied for sim_ros2_v1, repository does not exist
```

**原因:** イメージがまだ無い状態で `docker compose up` すると、Compose はまず
Docker Hub から `sim_ros2_v1:jazzy` を探しに行く。そこには無いので失敗を表示し、
その後 `build:` の定義に従ってローカルでビルドする。**ビルドが進めば実害はない。**

**対処:** 不要。気になる場合は `./scripts/up.sh` を使う（イメージが無ければ先に
ビルドするので、この表示が出ない）。

### 7.6 noVNC は開くが画面が出ない

**症状:** `http://localhost:6080/vnc.html` のページは開くのに、「接続」を押しても画面が出ない。
turtlesim を起動すると、`no Qt platform plugin could be initialized` を含むエラーで終わる。

**確認**（コンテナ内）

```bash
tail -5 /var/log/xvfb.log
```

次の表示があれば、この節の原因に当たる。

```
Fatal server error:
(EE) Server is already active for display 1
	If this server is no longer running, remove /tmp/.X1-lock
	and start again.
```

**原因:** コンテナを作り直さずに再起動した（Docker Desktop や Mac の再起動を含む）とき、
前回の画面のロックファイル `/tmp/.X1-lock` が残っていて、Xvfb が「すでに動いている」と判断した。
Xvfb が起動しないので、fluxbox と x11vnc も起動しない。ページを出す websockify だけが動くため、ブラウザは開く。

**対処:** コンテナを作り直す（Mac で）。ビルド成果物は残る。

```bash
./scripts/down.sh
./scripts/up.sh
```

2026-12-31 に、`entrypoint.sh` が起動時に古いロックを消すようにした。`entrypoint.sh` はイメージの中に
入っているので、それより前に作ったイメージを使っている場合は、`down.sh` と `up.sh` の間でイメージも作り直す。

```bash
docker compose -f docker-compose/docker-compose.yml build
```

ビルドのキャッシュが残っていないと、パッケージをすべて入れ直すので時間がかかり、版も新しくなることがある。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-08-04 | 初版。README からトラブルシューティングを分離して作成 |
| 2026-10-05 | 5.6（ros2 が見つからない）・7.4（ポート衝突）・7.5（pull access denied）を追加 |
| 2026-11-27 | 3.5（PyCharm のプレビューで別ファイルの見出しへジャンプしない）を追加 |
| 2026-12-31 | 4.1（QoS 不一致）の症状を、P07 で確かめた動作に合わせて訂正。`echo` は送る側に合わせるため見えること、警告が 1 回出ること、`echo` に何も出ないときの見方を書いた。1 章の索引も合わせた（実機で確認済み） |
| 2026-12-31 | 7.6（noVNC は開くが画面が出ない）を追加。一時的なコンテナで、強制停止と再起動によって再現することと、`entrypoint.sh` の修正で直ることを確認済み |
| 2026-12-31 | 5.2（インターフェース変更が反映されない）に、届かなくなる症状・原因・`Topic type hash` での確かめ方を追加。Python のノードは起動し直すだけでよいことを書いた（実機で確認済み。C++ のノードについては未確認） |
| 2027-01-01 | 4.4（TF の変換が見つからない）に、`use_sim_time` の不揃い・シミュレーションの起動し直し・木が分かれたとき・配信が止まってもエラーが出ないことを追加（P15・P20 で確認） |
| 2027-01-01 | 6.5（Nav2 が動き出さない）を追加（P25 で確認） |
