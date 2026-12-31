# P07 QoS の実験 ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 3 時間 |
| 使うもの | `rclpy`、`ros2 topic`、エディタ（PyCharm）。turtlesim とブラウザは使わない |
| 作るもの | 配送の条件を起動時に切り替えられる `qos_publisher` と `qos_subscriber` |
| 前提 | [P06](P06_pub_sub_timer.md) まで進めた `sim_nodes_py` パッケージ |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P07 |
| 対応する公式チュートリアル | Using quality-of-service settings for lossy networks（概念は Concepts — Quality of Service） |

**目的:** 「トピックは見えるのに、データが来ない」状態を**自分で起こし、自分で直す**。
LiDAR などのセンサを扱うと出会いやすいので、ここで一度経験しておく。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（rclpy 7.1.12、通信の実装は Fast DDS）で、
条件を満たすノードを動かして確かめた。確かめ方の詳細は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：ターミナルを揃える](#0-準備ターミナルを揃える)
1. [Step 1 QoS を知る](#step-1-qos-を知る)
2. [Step 2 qos_publisher を書く](#step-2-qos_publisher-を書く)
3. [Step 3 qos_subscriber を書く](#step-3-qos_subscriber-を書く)
4. [Step 4 わざと繋がらなくする](#step-4-わざと繋がらなくする)
5. [Step 5 原因を調べて直す](#step-5-原因を調べて直す)
6. [Step 6 センサのデータを受け取る](#step-6-センサのデータを受け取る)
7. [Step 7 後から起動して、過去のデータを受け取る](#step-7-後から起動して過去のデータを受け取る)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：ターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | 送る側（`qos_publisher`）を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | 受け取る側（`qos_subscriber`）を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

---

## Step 1 QoS を知る

**QoS（Quality of Service）は、トピックの配送の条件**である。
P06 で `create_publisher` の最後に書いた `10` も、実は QoS の一部（ためておく数）だった。

この演習で使うのは、次の 3 つである。

| 設定 | 値 | 意味 |
|---|---|---|
| **Reliability**（信頼性） | `RELIABLE` | 届くまで送り直す |
| | `BEST_EFFORT` | 送り直さない。落ちたらあきらめて、次を送る |
| **Durability**（永続性） | `VOLATILE` | 送ったものを取っておかない |
| | `TRANSIENT_LOCAL` | 取っておいて、**後から来た受け手にも渡す** |
| **Depth**（ためる数） | 整数 | 直近の何件を取っておくか |

`10` のように数だけを渡すと、ほかは既定値の `RELIABLE`・`VOLATILE` になる。

**条件は、送る側と受け取る側がそれぞれ別に決める。** 受け取る側が、送る側の約束よりも
厳しいことを求めると、繋がらない。

```mermaid
flowchart LR
    P["送る側<br/>「ここまで約束する」"] --> Q{"約束は<br/>求めを満たすか"}
    S["受け取る側<br/>「ここまで求める」"] --> Q
    Q -->|"満たす"| OK["繋がる"]
    Q -->|"満たさない"| NG["繋がらない<br/>1 件も届かない"]
classDef default fill:#000,stroke:#fff,color:#fff
class P,S,Q,OK,NG default
```

### 1.1 予想する

`RELIABLE` のほうが `BEST_EFFORT` より厳しい。**次の 4 つは、それぞれ繋がるか。**
紙に「繋がる / 繋がらない」を書いてから先へ進む。Step 4 と Step 5 で確かめる。

| # | 送る側 | 受け取る側 | 予想 |
|:-:|---|---|---|
| 1 | `RELIABLE` | `RELIABLE` | |
| 2 | `RELIABLE` | `BEST_EFFORT` | |
| 3 | `BEST_EFFORT` | `RELIABLE` | |
| 4 | `BEST_EFFORT` | `BEST_EFFORT` | |

---

## Step 2 qos_publisher を書く

### 2.1 条件

内側の `sim_nodes_py/` に **`qos_publisher.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`qos_publisher`** にする |
| 2 | **`/qos_test`** に、**`std_msgs/msg/String`** を **1 秒ごと**に送る |
| 3 | 中身は `message 1`、`message 2`、… と、**番号が 1 つずつ増える**文字列にする |
| 4 | 文字列のパラメータ **`reliability`**（既定値 `reliable`）と **`durability`**（既定値 `volatile`）を持ち、起動時に指定された値で QoS を決める |
| 5 | Depth は **3** にする |
| 6 | 起動したときに、**どの設定で動いているか**を INFO のログに 1 回出す |
| 7 | 送るたびに、送った中身を INFO のログに出す |
| 8 | `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

新しく使う型のパッケージ `std_msgs` の `<depend>` を、`package.xml` に書き足す（P06 の Step 1 と同じ）。

> 💡 条件 6 は大事である。Step 4 以降で条件を何度も変えて試すので、
> **いま何で動いているかがログに無いと、結果を読み違える。**

### 2.2 使う API

| API | 役割 |
|---|---|
| `from std_msgs.msg import String` | 文字列 1 つのメッセージ。フィールドは `data` |
| `from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy` | QoS を表すもの |
| `QoSProfile(depth=…, reliability=…, durability=…)` | 配送の条件をまとめて作る |
| `ReliabilityPolicy.BEST_EFFORT` など | 設定の値。選択肢は Step 1 の表のとおり |
| `declare_parameter(名前, 既定値)` | パラメータを持つと宣言する（`Node` のメソッド） |
| `get_parameter(名前).value` | パラメータの値を取り出す（`Node` のメソッド） |

作った `QoSProfile` は、`create_publisher` の最後の引数に、`10` の代わりに渡す。

パラメータは、ここでは**起動時に値を渡す**ためだけに使う。詳しい使い方は P09 で扱う。

### 2.3 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：circle_driver との違い</summary>

形は P06 の `circle_driver` と同じである。違うのは次の 3 つ。

- `__init__` の最初のほうで、パラメータを宣言して値を取り出す
- 取り出した値から `QoSProfile` を作り、送り口に渡す
- 番号を覚えておく変数が要る

</details>

<details>
<summary>ヒント 2：__init__ の順番</summary>

1. 親クラスの `__init__` を呼び、名前を付ける
2. パラメータを**宣言**する（宣言する前に取り出すとエラーになる）
3. 値を取り出す
4. `QoSProfile` を作る
5. 送り口を作る
6. 番号の変数を用意し、タイマを作る

</details>

<details>
<summary>ヒント 3：文字列から設定の値を作る</summary>

パラメータの値は `'best_effort'` という**文字列**で、`QoSProfile` に渡すのは
`ReliabilityPolicy.BEST_EFFORT` という**設定の値**である。文字列のまま渡すと `AssertionError` になる。

変換の方法は 2 つある。どちらでもよい。

- 辞書を作る（キーが文字列、値が設定の値）
- `ReliabilityPolicy.get_from_short_key(文字列)` を使う。`DurabilityPolicy` にも同じものがある

</details>

<details>
<summary>ヒント 4：番号を数える</summary>

タイマから呼ばれるたびに 1 増やすので、メソッドの中だけの変数では消えてしまう。
`self.` を付けた変数に入れておく。

</details>

### 2.4 動かす

`setup.py` に `qos_publisher` を登録し、**ターミナル C** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

**ターミナル A** で動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py qos_publisher
```

**期待される結果（文言は自分で書いたもの）:** 設定が 1 行出て、その後は 1 秒に 1 行ずつ増える。

```
[INFO] [...] [qos_publisher]: reliability=reliable durability=volatile
[INFO] [...] [qos_publisher]: send: message 1
[INFO] [...] [qos_publisher]: send: message 2
```

`Ctrl+C` で止め、今度は設定を変えて起動する。

```bash
ros2 run sim_nodes_py qos_publisher --ros-args -p reliability:=best_effort
```

**期待される結果:** 1 行目が `reliability=best_effort durability=volatile` に変わる。確かめたら `Ctrl+C` で止める。

> ⚠️ **パラメータの名前を打ち間違えても、エラーは出ない。** 既定値のまま動く。
> だから 1 行目のログを毎回見る。

---

## Step 3 qos_subscriber を書く

### 3.1 条件

内側の `sim_nodes_py/` に **`qos_subscriber.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`qos_subscriber`** にする |
| 2 | **`/qos_test`** の **`std_msgs/msg/String`** を受け取る |
| 3 | パラメータ・Depth・起動時のログは、`qos_publisher` の条件 4〜6 と同じにする |
| 4 | 届くたびに、中身を INFO のログに出す |
| 5 | `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

使う API は、Step 2 と P06 の `create_subscription` で足りる。

<details>
<summary>ヒント：どこが変わるか</summary>

`qos_publisher` の QoS を作るところまでは、そのまま使える。
送り口・タイマ・番号の代わりに、P06 の `pose_logger` と同じ形の受け口を 1 つ作り、
最後の引数に `QoSProfile` を渡す。

</details>

### 3.2 動かす

`setup.py` に登録し、**ターミナル C** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

**ターミナル A** で送る側を動かす。

```bash
ros2 run sim_nodes_py qos_publisher
```

5 つほど送られるのを待ってから、**ターミナル B** で受け取る側を動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py qos_subscriber
```

**期待される結果（ターミナル B）:** 1 秒に 1 行ずつ届く。**番号は途中から始まる。**

```
[INFO] [...] [qos_subscriber]: reliability=reliable durability=volatile
[INFO] [...] [qos_subscriber]: receive: message 6
[INFO] [...] [qos_subscriber]: receive: message 7
[INFO] [...] [qos_subscriber]: receive: message 8
```

これが Step 1.1 の表の 1 番である。起動する前に送られた分は届いていない。この点は Step 7 で変える。

確かめたら、**ターミナル A と B** の両方を `Ctrl+C` で止める。

---

## Step 4 わざと繋がらなくする

表の 3 番を試す。

### 4.1 動かす

**ターミナル A:**

```bash
ros2 run sim_nodes_py qos_publisher --ros-args -p reliability:=best_effort
```

**ターミナル B:**

```bash
ros2 run sim_nodes_py qos_subscriber
```

**期待される結果**

- **ターミナル A:** 警告が 1 回出るが、その後も**何事もなかったように送り続ける**

  ```
  [WARN] [...] [qos_publisher]: New subscription discovered on topic 'qos_test', requesting incompatible QoS. No messages will be sent to it. Last incompatible policy: RELIABILITY
  ```

- **ターミナル B:** 警告が 1 回出て、その後は**何分待っても何も出ない**

  ```
  [INFO] [...] [qos_subscriber]: reliability=reliable durability=volatile
  [WARN] [...] [qos_subscriber]: New publisher discovered on topic 'qos_test', offering incompatible QoS. No messages will be received from it. Last incompatible policy: RELIABILITY
  ```

**手がかりは、この 1 行だけである。** 最後の `RELIABILITY` が、合わなかった設定の名前を示している。
（トピック名は、コードに書いたとおりに出る。`/qos_test` と書いていれば `'/qos_test'` になる）

### 4.2 警告も消してみる

**ターミナル B** を `Ctrl+C` で止め、ログのレベルを上げて動かし直す。

```bash
ros2 run sim_nodes_py qos_subscriber --ros-args --log-level error
```

**期待される結果:** 何も出ない。エラーで終わることもなく、ただ黙っている。

実際の開発では、ログが大量に流れて 1 行の警告を見落としたり、画面に出していないノードだったりする。
そのときに見えるのは、この「**無言で何も起きない**」状態である。

確かめたら **ターミナル B** を止め、4.1 のコマンドでもう一度動かしておく。
**A と B は、繋がらないまま Step 5 で使う。**

---

## Step 5 原因を調べて直す

警告を見なかったことにして、**ターミナル C** から原因を突き止める。

### 5.1 ふつうの確認では分からない

```bash
ros2 topic info /qos_test
```

**期待される結果:**

```
Type: std_msgs/msg/String
Publisher count: 1
Subscription count: 1
```

送り手も受け手も 1 つずついて、型も合っている。**ここだけ見ると、正常に見える。**

次に、データが流れているかを見る。

```bash
ros2 topic echo /qos_test
```

**期待される結果:** `data: message 7` のように、**ふつうに流れてくる**。`Ctrl+C` で止める。

> ⚠️ **`echo` で見えても、自分のノードに届くとは限らない。**
> `ros2 topic echo` は、起動したときに送る側の QoS を調べ、**自分のほうを合わせる**。
> だから `echo` では見えるのに、自分のノードには来ない、ということが起きる。

`echo` にも厳しい条件を付けると、`qos_subscriber` と同じ状態になる。

```bash
ros2 topic echo /qos_test --qos-reliability reliable
```

**期待される結果:** Step 4 と同じ `offering incompatible QoS` の警告が出るだけで、データは出ない。
`Ctrl+C` で止める。

### 5.2 QoS を突き合わせる

```bash
ros2 topic info /qos_test --verbose
```

**期待される結果（主要な行）:**

```
Publisher count: 1

Node name: qos_publisher
...
Endpoint type: PUBLISHER
...
QoS profile:
  Reliability: BEST_EFFORT
  History (Depth): UNKNOWN
  Durability: VOLATILE
...

Subscription count: 1

Node name: qos_subscriber
...
Endpoint type: SUBSCRIPTION
...
QoS profile:
  Reliability: RELIABLE
  History (Depth): UNKNOWN
  Durability: VOLATILE
```

**両者の `Reliability` と `Durability` を見比べる。** 送る側が `BEST_EFFORT`、受け取る側が `RELIABLE` で、
受け取る側のほうが厳しい。これが原因である。

`History (Depth)` が `UNKNOWN` なのは異常ではない。Depth は相手に伝わらない設定であり、
繋がるかどうかにも関係しない。

> 💡 **「見えるのに来ない」ときは、`ros2 topic info <トピック> --verbose`。** これだけは覚えておく。

### 5.3 動いているまま直せるか

パラメータを変えれば直りそうに見える。やってみる。

```bash
ros2 param set /qos_publisher reliability reliable
```

**期待される結果:** `Set parameter successful` と出る。**しかし、ターミナル B には何も届かない。**

もう一度 `ros2 topic info /qos_test --verbose` を打つと、送る側は `BEST_EFFORT` のままである。
変わったのはパラメータの値だけで、**QoS は送り口を作ったときに決まり、後から変わらない**。

### 5.4 直す

**受け取る側を、送る側に合わせる。** **ターミナル B** を `Ctrl+C` で止め、次のように動かす。

```bash
ros2 run sim_nodes_py qos_subscriber --ros-args -p reliability:=best_effort
```

**期待される結果:** `receive: message …` が流れ始める。これが表の 4 番である。

センサのように**送る側を自分で変えられない**ことが多いので、受け取る側を直すのが基本になる。

### 5.5 残りの 1 つを確かめる

表の 2 番（送る側 `RELIABLE`・受け取る側 `BEST_EFFORT`）が残っている。
予想を見直してから、自分でコマンドを組み立てて試す。結果をまとめると、次のようになる。

<details>
<summary>結果の表（4 つとも試してから開く）</summary>

| # | 送る側 | 受け取る側 | 結果 |
|:-:|---|---|---|
| 1 | `RELIABLE` | `RELIABLE` | 繋がる |
| 2 | `RELIABLE` | `BEST_EFFORT` | 繋がる（受け取る側のほうが緩い） |
| 3 | `BEST_EFFORT` | `RELIABLE` | **繋がらない** |
| 4 | `BEST_EFFORT` | `BEST_EFFORT` | 繋がる |

</details>

確かめたら、**ターミナル A と B** を `Ctrl+C` で止める。

---

## Step 6 センサのデータを受け取る

センサは、1 秒に何十回も新しい値を送る。古い値を送り直すより、次の値を送るほうがよいので、
ふつうは `BEST_EFFORT` を使う。rclpy には、そのための設定があらかじめ用意されている。

**ターミナル C** で中身を見る。

```bash
python3 -c "from rclpy.qos import qos_profile_sensor_data as q; print(q.reliability.name, q.durability.name, q.depth)"
```

**期待される結果:**

```
BEST_EFFORT VOLATILE 5
```

### 6.1 センサの代わりを動かす

**ターミナル A** で、この設定を使って送る。LiDAR の代わりである。

```bash
ros2 topic pub -r 1 --qos-profile sensor_data /qos_test std_msgs/msg/String "{data: lidar}"
```

**ターミナル B** で、`qos_subscriber` を**何も指定せずに**動かす。

```bash
ros2 run sim_nodes_py qos_subscriber
```

**期待される結果（ターミナル B）:** Step 4 と同じ警告が出て、何も届かない。

**センサのデータを受け取るときに起きやすいのが、これである。** 数だけを渡す `10` のような書き方は
`RELIABLE` になるので、送る側が `BEST_EFFORT` だと、P06 と同じ書き方のままでは届かない。
（S4 で使う Gazebo のブリッジは、既定では `RELIABLE` で送る。[P21](P21_obstacle_avoider.md) で確かめる。）

### 6.2 直す

**ターミナル B** を止め、自分で直して `receive: lidar` が出ることを確かめる。

自分のノードでセンサのトピックを受け取るときは、`create_subscription` の最後の引数に
`qos_profile_sensor_data` をそのまま渡せばよい。

確かめたら、**ターミナル A と B** を `Ctrl+C` で止める。

---

## Step 7 後から起動して、過去のデータを受け取る

今度は **Durability** を変える。

地図のように、**1 回しか送らないが、後から起動したノードにも渡したい**データがある。
`VOLATILE` のままだと、送った後に起動したノードは、いつまでも地図を受け取れない。

### 7.1 両方を TRANSIENT_LOCAL にする

**ターミナル A:**

```bash
ros2 run sim_nodes_py qos_publisher --ros-args -p durability:=transient_local
```

**`message 5` が送られるのを待ってから、ターミナル B:**

```bash
ros2 run sim_nodes_py qos_subscriber --ros-args -p durability:=transient_local
```

**期待される結果（ターミナル B）:** 起動した直後に**過去の 3 件がまとめて**届き、その後は 1 秒に 1 件になる。

```
[INFO] [1798692823.42...] [qos_subscriber]: reliability=reliable durability=transient_local
[INFO] [1798692823.60...] [qos_subscriber]: receive: message 3
[INFO] [1798692823.60...] [qos_subscriber]: receive: message 4
[INFO] [1798692823.60...] [qos_subscriber]: receive: message 5
[INFO] [1798692823.90...] [qos_subscriber]: receive: message 6
[INFO] [1798692824.90...] [qos_subscriber]: receive: message 7
```

番号は起動したタイミングで変わる。**時刻（2 つ目の `[ ]`）がほぼ同じ行が 3 つ並ぶ**ことを確かめる。
起動する前に送られたものなので、送る側が取っておいた分である。

### 7.2 取っておく数を変える

3 件だったのは、Depth を 3 にしたからである。**ターミナル A と B** を止め、
`qos_publisher.py` の Depth を **1** に変えて、7.1 をもう一度試す（コードだけの変更なので、ビルドは要らない）。

**期待される結果:** まとめて届くのは、**最新の 1 件だけ**になる。

地図のように最新のものだけあればよいデータでは、このように Depth を 1 にする。

> 💡 届く数は、送る側と受け取る側の Depth の**小さいほう**になる。
> 受け取る側だけを 1 にしても、結果は同じである。

確かめたら、Depth を 3 に戻す。

### 7.3 片方だけにする

次の 2 つを、**結果を予想してから**試す。どちらも、`message 5` が送られてから受け取る側を起動する。

| # | 送る側の `durability` | 受け取る側の `durability` | 予想 |
|:-:|---|---|---|
| 5 | `transient_local` | `volatile` | |
| 6 | `volatile` | `transient_local` | |

<details>
<summary>結果（2 つとも試してから開く）</summary>

| # | 結果 |
|:-:|---|
| 5 | **繋がるが、過去の分は届かない。** 新しく送られたものだけが届く |
| 6 | **繋がらない。** 警告の最後が `Last incompatible policy: DURABILITY` になる |

考え方は Reliability と同じで、受け取る側の求めが送る側の約束より厳しいと繋がらない。
過去の分を受け取るには、**両方**を `transient_local` にする。

</details>

### 7.4 もう 1 つの条件

両方を `transient_local` にしたうえで、**受け取る側**に `-p reliability:=best_effort` も付けて試す。
`-p` は 2 つ続けて書ける。

```bash
ros2 run sim_nodes_py qos_subscriber --ros-args -p durability:=transient_local -p reliability:=best_effort
```

**期待される結果:** 繋がるが、**過去の分は届かない**。警告も出ない。

過去の分は「送り直し」の仕組みで渡される。`BEST_EFFORT` は送り直しを求めない設定なので、届かない。
`TRANSIENT_LOCAL` は、**両方を `RELIABLE` にして**使う。

確かめたら、**ターミナル A と B** を `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、「繋がらない状態」と「過去の分が届く状態」を自分で起こせれば、P07 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `ros2 topic echo /scan` ではデータが見えるのに、自分のノードには 1 件も届かない。
   最初に疑うことは何か。どのコマンドで確かめるか。
2. `RELIABLE` で送り、`BEST_EFFORT` で受け取ると繋がる。逆が繋がらないのはなぜか。
3. すべてのノードを `RELIABLE` で書けば、不一致は起きないのではないか。センサではなぜそうしないのか。
4. `TRANSIENT_LOCAL` で送っていた `qos_publisher` を止めた**後**で、`TRANSIENT_LOCAL` の
   `qos_subscriber` を起動した。過去の分は届くか。予想してから試す。
5. Step 5.3 で、パラメータを変えても直らなかったのはなぜか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 設定を変えたのに、起動時のログが既定値のまま | パラメータの名前の打ち間違い。大文字と小文字も区別される | `reliability` / `durability` の綴りを確かめる |
| 設定を変えたのに既定値のまま動き、`This syntax is deprecated` の警告も出る | `--ros-args` を付けずに `-p` を書いた | `--ros-args -p 名前:=値` の順に書く |
| `UnknownROSArgsError` | `--ros-args` の後の `-p` が抜けている | 値ごとに `-p` を付ける |
| `KeyError: 'BESTEFFORT'` のように出て終わる | 値の打ち間違い（文字列から設定の値を作れない） | `best_effort`、`transient_local` のように `_` でつなぐ |
| 値を渡すところで `AssertionError` | `QoSProfile` に文字列をそのまま渡している | Step 2 のヒント 3 |
| `History and/or depth settings are required.` | `QoSProfile` に `depth` を渡していない | `depth=3` を加える |
| `ParameterNotDeclaredException` | 宣言する前に `get_parameter` を呼んでいる | `declare_parameter` を先に書く |
| 条件は合っているはずなのに届かない | 前に起動したノードが残っているか、トピック名が違う | `ros2 topic info /qos_test --verbose` で、ノードの名前と数を見る |
| `ros2 topic` が `Unknown topic` や `does not appear to be published yet` と出す | 送る側が動いていないか、まだ見つかっていない | 送る側を確かめ、数秒待ってもう一度打つ |
| Step 7 で過去の分が届かない | 片方が `volatile`、またはどちらかが `best_effort` になっている | 両方の起動時のログを見比べる |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. QoS の不一致。`ros2 topic echo` は送る側に合わせるので、見えても安心できない。
   `ros2 topic info /scan --verbose` で、両者の `Reliability` と `Durability` を見比べる。
2. 受け取る側の求めが、送る側の約束を超えるため。`RELIABLE` の送り手は「届くまで送り直す」と約束しており、
   それを求めない受け手とも繋がる。`BEST_EFFORT` の送り手は送り直さないので、`RELIABLE` の求めに応えられない。
3. 送り直しに手間と時間がかかるため。センサの値はすぐに新しいものが来るので、
   古い値を届け直すより、次の値を早く届けるほうがよい。
4. 届かない。取っておいた分は**送る側のノードが持っている**ので、ノードが終わると一緒に消える。
   警告も出ない（相手がいないだけなので、不一致ではない）。
5. パラメータの値が変わっただけで、送り口は作り直されていないため。QoS は送り口や受け口を**作ったとき**に決まる。
   変えるには、ノードを起動し直す。

理論のまとめは [`docs/ros2_essentials.md` 3 章](../docs/ros2_essentials.md#3-qos-の考え方) にある。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。条件を満たす 2 つのノードをコンテナの一時的なワークスペースで動かし、Reliability と Durability の組み合わせ・警告の文言・`ros2 topic info` / `echo` / `param set` の結果・Depth ごとに届く数・エラー文を確認済み（rclpy 7.1.12、`rmw_fastrtps_cpp` 8.4.4。コードは載せない方針のため省略）。多数のノードを同時に動かした測定では、受け取る側が 3 秒の間に 1 件も受け取らないことが 1 回あり、負荷を下げて繰り返した 4 回では起きなかった。PyCharm での操作は未確認 |
| 2027-01-01 | 「S4 の `/scan` で必ず起きる」という趣旨の説明を訂正（P21 で確認。Gazebo のブリッジは、既定では `/scan` を `RELIABLE` で送る） |
