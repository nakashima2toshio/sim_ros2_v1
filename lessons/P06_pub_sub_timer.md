# P06 パブリッシャ・サブスクライバ・タイマ ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 3 時間 |
| 使うもの | turtlesim、`rclpy`、エディタ（PyCharm）、ブラウザ（noVNC） |
| 作るもの | 亀に円を描かせる `circle_driver` と、亀の位置をログに出す `pose_logger` |
| 前提 | [P05](P05_create_package.md) で作った `sim_nodes_py` パッケージ |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P06 |
| 対応する公式チュートリアル | Writing a simple publisher and subscriber (Python) |

**目的:** トピックに送る側（パブリッシャ）と受け取る側（サブスクライバ）を、自分で書けるようになる。
P02 でコマンドから行ったことを、今度はノードにやらせる。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4）で、条件を満たすノードを動かして確かめた。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 依存を書き足す](#step-1-依存を書き足す)
2. [Step 2 circle_driver を書く](#step-2-circle_driver-を書く)
3. [Step 3 亀に円を描かせる](#step-3-亀に円を描かせる)
4. [Step 4 pose_logger を書く](#step-4-pose_logger-を書く)
5. [Step 5 2 つを同時に動かす](#step-5-2-つを同時に動かす)
6. [Step 6 わざと固まらせる](#step-6-わざと固まらせる)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る |
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim を動かす（起動したら触らない） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | `circle_driver` を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | `pose_logger` を動かす |
| **ターミナル D** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

P05 のパッケージがあることを、**ターミナル D** で確かめる。

```bash
ros2 pkg executables sim_nodes_py
```

**期待される結果:**

```
sim_nodes_py hello_node
```

`Package 'sim_nodes_py' not found` と出たら、[P05](P05_create_package.md) のビルドと `source` からやり直す。

---

## Step 1 依存を書き足す

この演習では、新しく 2 つのパッケージの**メッセージ型**を使う。

| 型 | パッケージ | 使うノード |
|---|---|---|
| `geometry_msgs/msg/Twist` | `geometry_msgs` | `circle_driver` |
| `turtlesim/msg/Pose` | `turtlesim` | `pose_logger` |

`package.xml` の `<depend>rclpy</depend>` に続けて、この 2 つのパッケージの `<depend>` を書き足す。

書けたら、**ターミナル D** で確かめる（場所は `/workspace/ros2_ws`）。

```bash
rosdep check --from-paths src --ignore-src
```

**期待される結果:**

```
All system dependencies have been satisfied
```

---

## Step 2 circle_driver を書く

### 2.1 書く前に考える

亀に「前進しながら回る」指令を送り続けると、円を描く。

**前進の速さを 2.0、回る速さを 1.0（ラジアン/秒）にすると、円の半径と、1 周にかかる時間はいくつになるか。**
紙に書いてから先へ進む。答え合わせは Step 5 でする。

<details>
<summary>ヒント</summary>

- 1 周はおよそ 6.28 ラジアンである。回る速さから、1 周にかかる時間が分かる。
- その時間に前進した距離が、円の周の長さになる。

</details>

### 2.2 条件

内側の `sim_nodes_py/` に **`circle_driver.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`circle_driver`** にする |
| 2 | **`/turtle1/cmd_vel`** に、**`geometry_msgs/msg/Twist`** を送る |
| 3 | **タイマ**を使い、**0.5 秒ごと**に送る |
| 4 | 前進の速さは 2.0、回る速さは 1.0 にする |
| 5 | `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

どのフィールドが前進で、どれが回転かは、[P02](P02_topics_and_messages.md) で調べた。
忘れていたら `ros2 interface show geometry_msgs/msg/Twist` で確かめる。

### 2.3 使う API

| API | 役割 |
|---|---|
| `from geometry_msgs.msg import Twist` | 型を取り込む。`geometry_msgs/msg/Twist` の `/` が `.` に変わった形である |
| `create_publisher(型, トピック名, 10)` | 送り口を作って返す（`Node` のメソッド） |
| `create_timer(秒, 関数)` | 決まった間隔で関数を呼ぶ（`Node` のメソッド） |
| `publish(メッセージ)` | メッセージを 1 つ送る（送り口のメソッド） |
| `rclpy.spin(ノード)` | ノードを動かし続ける。**これを呼んでいる間だけ、タイマや受信が働く** |
| `rclpy.try_shutdown()` | 通信を使い終える。すでに終わっていてもエラーにしない |

`create_publisher` の最後の `10` は、送りきれない分をためておく数である。
この設定（QoS）は P07 で詳しく扱うので、ここでは `10` のままでよい。

### 2.4 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：全体の形</summary>

P05 の `hello_node` と同じ「import → クラス → `main`」の形になる。違いは 2 つである。

- クラスに、**タイマから呼ばれるメソッド**が 1 つ増える
- `main` で、ノードを作った後に `rclpy.spin()` を呼ぶ

</details>

<details>
<summary>ヒント 2：__init__ ですること</summary>

「準備」だけをする。送るのはここではない。

1. 親クラスの `__init__` を呼び、名前を付ける
2. 送り口を作り、**`self.` を付けた変数に入れておく**（後で別のメソッドから使うため）
3. タイマを作る

</details>

<details>
<summary>ヒント 3：タイマから呼ばれるメソッド</summary>

呼ばれるたびに、次の 3 つをする。

1. 空の `Twist` を作る
2. 前進と回転のフィールドに値を入れる
3. 送り口で送る

タイマに渡すのは**関数そのもの**であり、呼び出した結果ではない。名前の後ろに `()` を付けない。

</details>

<details>
<summary>ヒント 4：値の型</summary>

`Twist` のフィールドは小数である。`2` ではなく **`2.0`** と書く。
`2` と書くと、送る前にプログラムごと落ちる。

</details>

<details>
<summary>ヒント 5：Ctrl+C で静かに終わる</summary>

`rclpy.spin()` の最中に `Ctrl+C` を押すと、`KeyboardInterrupt` という例外が起きる。

- `rclpy.spin()` を `try` で囲み、この例外を受け止めて何もしない
- 片付けは、どう終わっても実行されるように `finally` に書く
- 片付けの最後は、P05 の `rclpy.shutdown()` ではなく **`rclpy.try_shutdown()`** にする。
  `Ctrl+C` のときは ROS 2 側がすでに通信を終えているため、`shutdown()` だと「もう終わっている」というエラーになる

外から終了させられたときの例外 `ExternalShutdownException`（`rclpy.executors` にある）も、一緒に受け止めておくとよい。
launch から止めるときに役に立つ（P14）。

</details>

<details>
<summary>ヒント 6：お手本を読む</summary>

公式チュートリアルのコードが、コンテナに入っている。文字列を送るノードである。

```bash
cat /opt/ros/jazzy/lib/python3.12/site-packages/examples_rclpy_minimal_publisher/publisher_member_function.py
```

このお手本には、条件 5（`Ctrl+C`）の処理が入っていない。

</details>

---

## Step 3 亀に円を描かせる

### 3.1 登録してビルドする

P05 の Step 5 と同じように、`setup.py` の `console_scripts` に `circle_driver` を登録する。

> ⚠️ **行の終わりの `,` を忘れない。** 2 行目を足すときに 1 行目の `,` が抜けていると、
> ビルドが失敗する。しかも前回ビルドした結果が残っているので、**古い登録のまま動いてしまい、気づきにくい**。

**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

**期待される結果:** `Summary: 1 package finished` と出る。`Failed` が無いことを確かめる。

### 3.2 動かす

**ターミナル B** で実行する。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py circle_driver
```

**期待される結果**

- **ターミナル B:** 終了せずに動き続ける（ログを書いていなければ、何も出ない）
- **ブラウザ:** 亀が左回りに円を描き続け、同じ円をなぞる

### 3.3 送る間隔を測る

**ターミナル D** で実行する。

```bash
ros2 topic hz /turtle1/cmd_vel
```

**期待される結果:** `average rate: 2.0` 前後。0.5 秒ごとなので、1 秒に 2 回である。
数字が出たら `Ctrl+C` で止める。

> 💡 turtlesim は、指令が 1 秒より長く途切れると亀を止める（[P02](P02_topics_and_messages.md)）。
> タイマを 2 秒にすると、**動いては止まる**動きになる。0.5 秒はそれより十分に短い。

### 3.4 止める

**ターミナル B** で `Ctrl+C` を押す。

**期待される結果:** エラーを出さずに終わり、亀は約 1 秒以内に止まる。

`KeyboardInterrupt` や `RCLError` で終わる長い表示が出たら、条件 5 を満たしていない。ヒント 5 を見る。

---

## Step 4 pose_logger を書く

### 4.1 条件

内側の `sim_nodes_py/` に **`pose_logger.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`pose_logger`** にする |
| 2 | **`/turtle1/pose`** の **`turtlesim/msg/Pose`** を受け取る |
| 3 | 亀の `x` と `y` を、INFO のログに出す |
| 4 | `x` か `y` が **1.0 より小さい、または 10.0 より大きい**ときは、INFO の代わりに WARN で出す（壁に近い） |
| 5 | ログは**多くても 1 秒に 1 回**にする |
| 6 | `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

**まず条件 1〜3 だけで動かしてみるとよい。** `/turtle1/pose` は 1 秒に約 62 回届くので、
なぜ条件 5 が要るのかがすぐに分かる。

### 4.2 使う API

| API | 役割 |
|---|---|
| `create_subscription(型, トピック名, 関数, 10)` | 届くたびに関数を呼ぶ（`Node` のメソッド） |
| `info(...)` / `warning(...)` | INFO / WARN のログを出す（ロガーのメソッド） |
| `throttle_duration_sec=秒` | ログのメソッドに付ける引数。その秒数に 1 回だけ出す |

`Pose` のフィールドは、`ros2 interface show turtlesim/msg/Pose` で確かめる。

### 4.3 ヒント

<details>
<summary>ヒント 1：circle_driver との違い</summary>

- 送り口とタイマの代わりに、受け口を 1 つ作る
- 自分から動くのではなく、**届いたら呼ばれる**
- `main` の形は同じである

</details>

<details>
<summary>ヒント 2：届いたときに呼ばれるメソッド</summary>

届いたメッセージが引数として渡されるので、`self` のほかに**引数を 1 つ**受け取る。
その引数から、`x` と `y` を取り出せる。

</details>

<details>
<summary>ヒント 3：小数の桁を揃える</summary>

`x` と `y` は桁の多い小数である。Python の f 文字列で `:.2f` を付けると、小数点以下 2 桁になる。

</details>

<details>
<summary>ヒント 4：お手本を読む</summary>

```bash
cat /opt/ros/jazzy/lib/python3.12/site-packages/examples_rclpy_minimal_subscriber/subscriber_member_function.py
```

</details>

---

## Step 5 2 つを同時に動かす

### 5.1 登録してビルドする

`pose_logger` も `setup.py` に登録し、**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

### 5.2 動かす

**ターミナル B** で `circle_driver` を動かす。

```bash
ros2 run sim_nodes_py circle_driver
```

**ターミナル C** で `pose_logger` を動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py pose_logger
```

**期待される結果（ターミナル C、文言は自分で書いたもの）:** 1 秒に 1 行ずつ、位置が変わりながら出続ける。

```
[INFO] [...] [pose_logger]: x=7.23 y=6.49
[INFO] [...] [pose_logger]: x=7.33 y=8.42
[INFO] [...] [pose_logger]: x=5.75 y=9.53
[INFO] [...] [pose_logger]: x=3.96 y=8.79
```

**Step 2.1 の答え合わせをする。** 亀が最初の位置（5.54, 5.54）から円を描き始めていれば、
`x` はおよそ 3.5〜7.5、`y` はおよそ 5.5〜9.5 の範囲を動く。幅が 4 なので、**半径は 2.0** である。
`2.0 ÷ 1.0`、つまり**前進の速さ ÷ 回る速さ**で求められる。1 周は約 6.3 秒である。

> 💡 Step 3 で亀を動かした後は、円の位置がずれている。
> 揃えたいときは `circle_driver` を止め、`ros2 service call /reset std_srvs/srv/Empty` で
> 最初の位置に戻してから動かす。

### 5.3 つながりを確かめる

**ターミナル D** で実行する。

```bash
ros2 node list
```

**期待される結果:**

```
/circle_driver
/pose_logger
/turtlesim
```

2 つのノードは、**お互いのことを何も知らない**。間に turtlesim を挟んで、トピックだけでつながっている。

```mermaid
flowchart LR
    CD["circle_driver"] -->|"/turtle1/cmd_vel"| TS["turtlesim"]
    TS -->|"/turtle1/pose"| PL["pose_logger"]
classDef default fill:#000,stroke:#fff,color:#fff
class CD,TS,PL default
```

### 5.4 片方だけ止める

`pose_logger` を動かしたまま、**ターミナル B** の `circle_driver` を `Ctrl+C` で止める。

**期待される結果（ターミナル C）:** エラーにはならず、同じ位置が出続ける。
亀は止まっても位置を送り続けているためである。

### 5.5 警告を出させる

`circle_driver` を止めたまま、**ターミナル D** で亀を壁の近くへ移動させる。

```bash
ros2 service call /turtle1/teleport_absolute turtlesim/srv/TeleportAbsolute "{x: 0.5, y: 5.5, theta: 0.0}"
```

**期待される結果（ターミナル C）:** `INFO` が `WARN` に変わる。

```
[WARN] [...] [pose_logger]: x=0.50 y=5.50
```

レベルを分けておくと、[P04](P04_launch_logs_bag.md) の方法で絞り込める。
**ターミナル C** の `pose_logger` を `Ctrl+C` で止め、次のように起動すると、WARN だけが出る。

```bash
ros2 run sim_nodes_py pose_logger --ros-args --log-level warn
```

確かめたら `Ctrl+C` で止める。

---

## Step 6 わざと固まらせる

**この演習で一番大事な失敗を、自分で起こしておく。**

### 6.1 予想する

`circle_driver` のタイマから呼ばれるメソッドの**最初**に、次の 2 つを足す。

- ファイルの先頭に `import time`
- メソッドの最初の行に `time.sleep(3.0)`

タイマは 0.5 秒のままである。**亀はどう動くか**を予想してから、次へ進む。

### 6.2 動かす

コードだけの変更なので、ビルドは要らない。亀を最初の位置に戻してから、**ターミナル B** で動かす。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

```bash
ros2 run sim_nodes_py circle_driver
```

**期待される結果（ブラウザ）:** 亀は 1 秒ほど動いては、2 秒ほど止まる。これを繰り返す。
0.5 秒ごとのはずの指令が、3 秒に 1 回になっている。

### 6.3 ほかの仕事も止まっている

動かしたまま、**ターミナル D** でパラメータを問い合わせる。

```bash
ros2 param get /circle_driver use_sim_time
```

**期待される結果:** 答えは出るが、**6〜9 秒ほど待たされる**。

```
Boolean value is: False
```

`time.sleep(3.0)` を消して動かし直し、同じコマンドを何度か打って比べる。
今度は 1〜4 秒ほどで返る（この時間は、コマンド自体の準備にかかる分である）。

**なぜか。** `rclpy.spin()` は、タイマ・受信・問い合わせへの返事を、**1 つずつ順番に**片付けている。
1 つの関数が 3 秒止まれば、その間はほかの何も進まない。

> **コールバック（タイマや受信で呼ばれる関数）の中では、待たない。すぐに終わらせる。**
> 間隔を空けたいときは、`time.sleep()` ではなくタイマの秒数で決める。
> 時間のかかる処理が必要なときの方法は P13 で扱う。

**確かめたら、足した 2 つを消して元に戻す。**

---

## 到達確認

次の 4 問に答えられ、亀が円を描いている間、`pose_logger` がその位置を出し続ければ、P06 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `rclpy.spin()` を呼び忘れると、`circle_driver` はどうなるか。それはなぜか。
2. 半径を 1.0 にするには、どの値をどう変えればよいか（答えは 1 つではない）。
3. 送り先のトピック名を `/turtle/cmd_vel` と書き間違えた。何が起き、どうやって見つけるか。
4. コールバックの中で `time.sleep(3.0)` を使うと、送信の間隔のほかに何が影響を受けるか。

4 問目まで答えたら、`turtlesim` などを `Ctrl+C` で止める。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `No executable found` | 登録していないか、登録した後のビルドに失敗している | `setup.py` を確かめ、ビルドの結果に `Failed` が無いか見る |
| ビルドが `Failed` になり、`'distutils.core.setup()' was never called` と出る | `setup.py` の書き間違い。`console_scripts` の行の終わりの `,` が抜けている | `,` を補って、ビルドし直す |
| 起動してすぐ、何も出さずに終わる | `rclpy.spin()` を呼んでいない | `main` でノードを作った後に呼ぶ |
| ``Assertion `PyFloat_Check(field)' failed.`` と出て落ちる | 小数のフィールドに整数を入れている | `2` を `2.0` に直す |
| `TypeError: 'NoneType' object is not callable` | タイマに渡す関数の名前に `()` を付けている | `()` を取る |
| `callback should be either be callable with one argument` を含む `RuntimeError` | 受信で呼ばれるメソッドに、メッセージを受け取る引数が無い | `self` の後に引数を 1 つ足す |
| エラーは出ないが、亀が動かない | トピック名が違う | `ros2 topic info /turtle1/cmd_vel` の `Publisher count` が 0 なら、送り先が違っている |
| 亀が動いては止まる | 送る間隔が 1 秒より長いか、`time.sleep()` が残っている | タイマの秒数を見直し、`time.sleep()` を消す |
| 亀が壁にぶつかり、turtlesim に `Oh no! I hit the wall!` が出る | 円が画面からはみ出している | `/reset` で最初の位置に戻す。前進の速さを 2.0 に戻す |
| `Ctrl+C` で `KeyboardInterrupt` が出る | 例外を受け止めていない | Step 2 のヒント 5 |
| `Ctrl+C` で `rcl_shutdown already called` が出る | 片付けで `rclpy.shutdown()` を呼んでいる | `rclpy.try_shutdown()` にする |
| `pose_logger` を `Ctrl+C` で止めたとき、まれに `RuntimeError: Unable to convert call argument` が出る | メッセージを受け取っている最中に止めたため | 書き方の誤りではない。もう一度試して出なければ、気にしなくてよい |
| ログが速すぎて読めない | 1 秒に約 62 回届くのを、すべて出している | `throttle_duration_sec` を付ける |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. 起動してすぐに終了し、亀は動かない。タイマも受信も、`rclpy.spin()` が動いている間にしか働かないため。
   `spin()` を呼ばなければ、`main` はそのまま最後まで進んで終わる。
2. 半径は「前進の速さ ÷ 回る速さ」なので、前進を 1.0 にするか、回転を 2.0 にする。
   前者はゆっくり（1 周約 6.3 秒）、後者は速く（1 周約 3.1 秒）回る。
3. エラーは出ず、亀が動かないだけである。`ros2 topic info /turtle1/cmd_vel` で見ると、
   `Publisher count: 0` になっている。間違えた `/turtle/cmd_vel` のほうは `Subscription count: 0` である。
   **ROS 2 は、相手のいないトピックに送ってもエラーにしない。**
4. そのノードの仕事がすべて止まる。受信やパラメータの問い合わせへの返事も、終わるまで待たされる。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。条件を満たす 2 つのノードと、失敗例のノードをコンテナの一時的なワークスペースで動かし、位置・送信間隔・エラー文・`param get` の待ち時間（`time.sleep` ありは 10 回で 6.0〜9.0 秒、なしは続けて測った 5 回で 0.8〜3.9 秒）を確認済み（turtlesim 1.8.4。コードは載せない方針のため省略）。`Ctrl+C` での `RuntimeError` は 1 回だけ出て、繰り返した 10 回では出なかった。亀の動きは画面ではなく位置のログで確認したため、ブラウザの見え方と、PyCharm での操作は未確認 |
