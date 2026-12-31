# P12 アクションのサーバとクライアント ★3

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | turtlesim、P10 の `MoveTo.action`、ブラウザ（noVNC） |
| 作るもの | 亀を目標の位置まで動かす `move_to_server` と、それに頼む `move_to_client` |
| 前提 | [P10](P10_custom_interfaces.md) の `sim_interfaces` がビルドできていること。[P11](P11_namespace_remap.md) の名前空間が分かること |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P12 |
| 対応する公式チュートリアル | Creating an action / Writing an action server and client (Python) |

**目的:** 時間がかかり、途中経過が欲しく、途中でやめたくもなる仕事を、アクションとして実装できるようになる。

**コードは自分で書く。** 本書には完成したコードを載せない。条件と使う API を示し、詰まったときのヒントを段階的に置く。

本書のコマンドの出力とエラー文は、このプロジェクトのコンテナ（turtlesim 1.8.4、rclpy 7.1.12）で、
条件を満たすノードと、わざと間違えたノードを動かして確かめた。
自分で決めてよいログの文言は「例」と書いた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 アクションの流れを知る](#step-1-アクションの流れを知る)
2. [Step 2 move_to_server を書く](#step-2-move_to_server-を書く)
3. [Step 3 固まるのを見て、直す](#step-3-固まるのを見て直す)
4. [Step 4 move_to_client を書く](#step-4-move_to_client-を書く)
5. [Step 5 途中でやめさせる](#step-5-途中でやめさせる)
6. [Step 6 仕事を断る](#step-6-仕事を断る)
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
| **ターミナル B** | Mac で `./scripts/sh.sh` | `move_to_server` を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 頼む側と、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B と C** の両方で、ビルドしたものを読み込んでおく。

```bash
source install/setup.bash
```

この演習では、亀を元の位置に戻すことが何度かある。そのときは**ターミナル C** で打つ。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

---

## Step 1 アクションの流れを知る

P03 では、turtlesim の `rotate_absolute` に「この向きになれ」と頼んだ。今度は、**頼まれる側を自分で作る**。

```mermaid
%%{ init: { "theme": "base", "themeVariables": {
  "background": "#000000", "mainBkg": "#000000",
  "textColor": "#ffffff", "lineColor": "#ffffff",
  "actorBkg": "#000000", "actorTextColor": "#ffffff",
  "actorLineColor": "#ffffff", "noteBkgColor": "#000000",
  "noteTextColor": "#ffffff", "noteBorderColor": "#ffffff" } } }%%
sequenceDiagram
    participant C as move_to_client
    participant S as move_to_server
    C->>S: Goal（ここへ動いて）
    S-->>C: 引き受ける / 断る
    Note over S: 亀を動かし続ける
    S-->>C: Feedback（あと 3.4）
    S-->>C: Feedback（あと 2.1）
    opt 途中でやめたいとき
        C->>S: Cancel（やめて）
        S-->>C: 分かった / 断る
    end
    S-->>C: Result（どう終わったか）
```

サービスと違うのは、**引き受けるかどうかの返事と、仕事の結果が別々に届く**ところである。

サーバ側には、書く関数が 3 つある。

| 関数 | 呼ばれるとき | すること |
|---|---|---|
| `goal_callback` | 頼まれたとき | 引き受けるか断るかを、**すぐに**返す |
| `cancel_callback` | やめてと言われたとき | 応じるか断るかを、**すぐに**返す |
| 実行コールバック | 引き受けた後 | **時間のかかる仕事**をする。終わったら結果を返す |

---

## Step 2 move_to_server を書く

### 2.1 条件

`src/sim_nodes_py/sim_nodes_py/` に **`move_to_server.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前も実行名も `move_to_server` |
| 2 | アクションの名前は `move_to`、型は P10 の `MoveTo`。`pose` を受け取り、`cmd_vel` を送る。**3 つとも相対名**（P11） |
| 3 | 引き受けたら、目標との距離が **0.1 より小さく**なるまで亀を動かす |
| 4 | 約 0.1 秒ごとに `cmd_vel` を送り、`remaining_distance` を Feedback で送る |
| 5 | 着いたら亀を止め、**成功**として終える。Result は `success` が真、`final_distance` が残りの距離 |
| 6 | やめてと言われたら**応じる**。亀を止め、**キャンセル**として終える。`success` は偽 |
| 7 | 引き受けたとき・やめてと言われたとき・終わったときに、INFO のログを出す |

`setup.py` の `entry_points` への登録と、`package.xml` の依存（`sim_interfaces`）も確かめる。

**まずは、これまでと同じ `rclpy.spin(node)` で書く。** 次の Step 3 で問題が起きるが、それを見るのが目的である。

### 2.2 使う API

| API | 役割 |
|---|---|
| `ActionServer(ノード, 型, 名前, 実行コールバック, goal_callback=…, cancel_callback=…)` | 頼まれる口を作る（`rclpy.action`） |
| `GoalResponse.ACCEPT` / `REJECT` | `goal_callback` が返す値（`rclpy.action`） |
| `CancelResponse.ACCEPT` / `REJECT` | `cancel_callback` が返す値（`rclpy.action`） |
| `goal_handle.request` | 頼まれた内容（`x`・`y`） |
| `goal_handle.publish_feedback(MoveTo.Feedback)` | 途中経過を送る |
| `goal_handle.is_cancel_requested` | やめてと言われて、応じたかどうか（真偽。`()` は付けない） |
| `goal_handle.succeed()` / `canceled()` / `abort()` | どう終わったかを決める |
| `time.sleep(秒)` | 少し待つ（Python の標準） |

実行コールバックは引数に `goal_handle` を受け取り、最後に **`MoveTo.Result` を返す**。

`goal_callback` が受け取るのは頼まれた内容そのもの（`x`・`y` を持つ）、`cancel_callback` が受け取るのは `goal_handle` である。

### 2.3 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：全体の形</summary>

- `pose` のコールバックは、届いた位置を `self` に**取っておくだけ**にする（P08 の `distance_server` と同じ）
- 実行コールバックは「取っておいた位置を見る → 判断する → 指令を送る → 少し待つ」の**繰り返し**にする
- 繰り返しの条件は `while rclpy.ok():` にする。`while True:` だと、`Ctrl+C` の後も送ろうとしてエラーが出る

</details>

<details>
<summary>ヒント 2：繰り返しの中の順番</summary>

1. 目標までの距離を計算する
2. やめてと言われていたら、止めて `canceled()`、結果を返す
3. 着いていたら、止めて `succeed()`、結果を返す
4. まだなら、`cmd_vel` と Feedback を送って 0.1 秒待つ

「止める」は、すべて 0 の `Twist` を送ることである。

</details>

<details>
<summary>ヒント 3：亀の動かし方</summary>

「**目標のほうを向く**」と「**進む**」に分けて考える。

- 目標の方向は `math.atan2(y の差, x の差)` で求まる。いまの向き（`pose` の `theta`）との差が、回すべき角度である
- 回る速さは「角度の差 × 2.0」くらいにする。差が小さくなると、自然に回るのをやめる
- 向きの差がまだ大きい（0.5 ラジアン以上）うちは、進む速さを 0 にする
- 進む速さは距離と同じ値にし、1.0 を上限にする（`min` を使う）。近づくと自然に遅くなる

</details>

<details>
<summary>ヒント 4：亀が遠回りに回る</summary>

角度の差が 3.14 を超えると、逆に回るほうが近い。差を -π〜π の範囲に収める決まった書き方がある。

差を `a` とすると、`math.atan2(math.sin(a), math.cos(a))` が、収めた後の値になる。

</details>

### 2.4 ビルドする

**ターミナル C** でビルドする（新しい実行名を足したので要る）。

```bash
colcon build --symlink-install --packages-up-to sim_nodes_py
```

---

## Step 3 固まるのを見て、直す

### 3.1 動かす

**ターミナル B** で動かす。

```bash
ros2 run sim_nodes_py move_to_server --ros-args -r __ns:=/turtle1
```

**ターミナル C** で、口ができたことを確かめる。

```bash
ros2 action info /turtle1/move_to -t
```

**期待される結果:**

```
Action: /turtle1/move_to
Action clients: 0
Action servers: 1
    /turtle1/move_to_server [sim_interfaces/action/MoveTo]
```

右上へ動くように頼む。`--feedback` を付けると、途中経過も表示される。

```bash
ros2 action send_goal --feedback /turtle1/move_to sim_interfaces/action/MoveTo "{x: 8.0, y: 8.0}"
```

**期待される結果（ターミナル C）:** 引き受けてもらえたのに、残りの距離が**まったく変わらない**。

```
Goal accepted with ID: 52bdaffd298c4f01b11b8fc697758e78

Feedback:
    remaining_distance: 3.4726798049862593

Feedback:
    remaining_distance: 3.4726798049862593
```

**期待される結果（ブラウザ）:** 亀は、その場で**回り続ける**。
（ヒント 3 と違う動かし方なら、まっすぐ進んで壁に当たり続けることもある。）

### 3.2 やめてと言ってみる

**ターミナル C** で `Ctrl+C` を押す。

**期待される結果（ターミナル C）:** やめてと頼んで、コマンドは終わる。

```
Canceling goal...
Executor is already spinning
```

2 行目は `ros2 action` コマンドの側の表示で、自分のコードの間違いではない（正しいサーバが相手でも出る）。

**期待される結果（ブラウザ）:** 亀は**止まらない**。

**期待される結果（ターミナル B）:** やめてと言われたときのログが**出ない**。

サーバは、位置も、やめてという頼みも、受け取っていない。別の頼みにも答えない。

```bash
timeout 6 ros2 param list /turtle1/move_to_server
```

**期待される結果:** 何も表示されないまま、6 秒で打ち切られる。

### 3.3 なぜか

P08 で、サービスの返事をコールバックの中で待つと固まった。**今度も同じ種類の問題である。**

`rclpy.spin()` は、コールバックを**1 つずつ**しか動かさない。実行コールバックの `while` が終わるまで、
`pose` のコールバックも `cancel_callback` も順番が回ってこない。

- 位置が更新されないので、いつまでも着かない
- 着かないので、`while` が終わらない

**`time.sleep()` で待っても、ほかのコールバックに順番は回らない。** 待っている間も、場所をふさいでいる。

### 3.4 直す

**ターミナル B** を `Ctrl+C` で止める。長いエラーが出るが、仕事の途中で止めたためである。

コールバックを**同時に動かせる**ようにする。`main()` の `rclpy.spin(node)` を、次の部品に置き換える。

| API | 役割 |
|---|---|
| `MultiThreadedExecutor()` | 複数のコールバックを、別々のスレッドで動かす係（`rclpy.executors`） |
| `add_node(ノード)` | 係にノードを任せる |
| `spin()` | 動かし始める（`rclpy.spin(node)` の代わり） |

<details>
<summary>ヒント</summary>

係を作る → ノードを任せる → 係の `spin()` を呼ぶ、の 3 行である。`try` の中に置くのは `spin()` だけでよい。

</details>

**いまは「実行コールバックで待つなら、こう書く」という決まった書き方として使ってよい。**
なぜこれで直るのか、これだけでは**直らない**のはどんなときかは、[P13](P13_executor_callback_groups.md) で扱う。

> 💡 公式のサンプルなどで、`ReentrantCallbackGroup` というものを一緒に使っているのを見かける。
> このサーバには要らない（付けなくても動くことを確かめた）。これも P13 で扱う。

### 3.5 確かめる

`/reset` で亀を戻し、3.1 と同じようにサーバを動かして、同じ仕事を頼む。

**期待される結果（ブラウザ）:** 亀が右上へ向きを変え、進んで止まる。

**期待される結果（ターミナル C、最後の部分）:** 残りの距離が減っていき、結果が届く（数値は少し違う）。

```
Result:
    success: true
final_distance: 0.09988942693411375

Goal finished with status: SUCCEEDED
```

もう一度、別の場所（`"{x: 2.0, y: 2.0}"`）を頼み、**途中で** `Ctrl+C` を押す。

**期待される結果（ブラウザ）:** 今度は、亀が途中で止まる。

**期待される結果（ターミナル B、例）:**

```
[INFO] [...] [turtle1.move_to_server]: cancel requested
[INFO] [...] [turtle1.move_to_server]: canceled at 5.47
```

> 💡 `ros2 action send_goal` を `Ctrl+C` で止めたとき、やめてという頼みが**届かないことも、まれにある**
> （試した中で 1 回あった）。頼んだ直後にコマンドが終わってしまうためである。止まらなければ、もう一度試す。

---

## Step 4 move_to_client を書く

### 4.1 条件

同じ場所に **`move_to_client.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前も実行名も `move_to_client`。アクションの名前は相対名の `move_to` |
| 2 | 目標の `x` と `y` を、**コマンドの引数**で受け取る |
| 3 | サーバがいなければ、1 秒ごとに WARN を出して待つ |
| 4 | 残りの距離を、1 秒に 1 回まで INFO で出す |
| 5 | 断られたら ERROR を出して終わる |
| 6 | 終わったら、**本当に成功したか**と `final_distance` を INFO で出して終わる |

### 4.2 使う API

| API | 役割 |
|---|---|
| `ActionClient(ノード, 型, 名前)` | 頼む口を作る（`rclpy.action`） |
| `wait_for_server(timeout_sec=1.0)` | サーバを待つ。いなければ偽を返す |
| `send_goal_async(MoveTo.Goal, feedback_callback=…)` | 頼む。Future を返す |
| `goal_handle.accepted` | 引き受けてもらえたか |
| `goal_handle.get_result_async()` | 結果を頼む。Future を返す |
| `sys.argv[1]`・`sys.argv[2]` | コマンドの引数（文字列） |

Future の待ち方は、P08 の `spawn_client` と同じ `rclpy.spin_until_future_complete` である。
**待つのが 2 回になる**ところだけが違う。

| 待つもの | 届くもの |
|---|---|
| 1 回目：`send_goal_async` | `goal_handle`（引き受けてもらえたか） |
| 2 回目：`get_result_async` | `status`（どう終わったか）と `result`（`MoveTo.Result`） |

**`status` の値**（`action_msgs.msg` の `GoalStatus` に名前がある）

| 値 | 名前 | 意味 |
|:-:|---|---|
| 4 | `STATUS_SUCCEEDED` | 成功 |
| 5 | `STATUS_CANCELED` | キャンセルされた |
| 6 | `STATUS_ABORTED` | サーバの側で失敗した |

### 4.3 ヒント

<details>
<summary>ヒント 1：引数の受け取り方</summary>

引数は文字列で届く。**`float()` で小数に直してから**入れる。
文字列や `int` のまま送ると、ノードが `Assertion 'PyFloat_Check(field)' failed` と言って落ちる。

</details>

<details>
<summary>ヒント 2：feedback_callback が受け取るもの</summary>

`MoveTo.Feedback` そのものではなく、それを包んだものが届く。
残りの距離は、受け取ったものの **`.feedback`** の中の `remaining_distance` である。

「1 秒に 1 回まで」は、P06 で使った `throttle_duration_sec` が使える。

</details>

### 4.4 確かめる

ビルドしてから、**ターミナル C** で頼む（サーバは B で動かしておく）。

```bash
ros2 run sim_nodes_py move_to_client 9.0 9.0 --ros-args -r __ns:=/turtle1
```

**期待される結果（ターミナル C、例）:** 残りの距離が減っていき、成功して終わる。

```
[INFO] [...] [turtle1.move_to_client]: remaining 4.89
[INFO] [...] [turtle1.move_to_client]: remaining 4.11
...
[INFO] [...] [turtle1.move_to_client]: status=4 ok=True success=True final=0.10
```

名前空間を付け忘れると、クライアントは `/move_to` を探し、サーバを待ち続ける。
頼む側と頼まれる側で、**同じ名前空間**にする。

---

## Step 5 途中でやめさせる

### 5.1 そのまま Ctrl+C を押す

`/reset` で亀を戻してから、遠くへ頼み、**途中で** `Ctrl+C` を押す。

```bash
ros2 run sim_nodes_py move_to_client 9.0 9.0 --ros-args -r __ns:=/turtle1
```

**期待される結果（ブラウザ）:** 亀は**止まらず、目標まで行く**。ターミナル B にも、やめてと言われたログは出ない。

**頼んだ側がいなくなっても、サーバは仕事を続ける。** `ros2 action send_goal` で止まったのは、
あのコマンドが `Ctrl+C` を受けて、**わざわざ「やめて」と頼んでいた**からである。

### 5.2 条件

`move_to_client.py` に書き足す。

| # | 条件 |
|:-:|---|
| 1 | 仕事の途中で `Ctrl+C` が押されたら、「やめて」と頼む |
| 2 | 返事が届くまで待ち、応じてもらえたかをログに出してから終わる |

| API | 役割 |
|---|---|
| `goal_handle.cancel_goal_async()` | やめてと頼む。Future を返す |
| 返事の `goals_canceling` | 応じてもらえた仕事の一覧。**断られると空**になる |

### 5.3 書いて、試す

<details>
<summary>ヒント 1：どこに書くか</summary>

`except KeyboardInterrupt:` の中に書く。引き受けてもらう前に `Ctrl+C` が押されることもあるので、
`goal_handle` があるときだけ頼む。

</details>

書けたら、5.1 と同じことを試す。次のエラーが出た人は、**多くの人が踏むところ**なので安心してよい。

```
AttributeError: 'NoneType' object has no attribute 'goals_canceling'
```

亀は止まるのに、返事が `None` になっている。

`rclpy.init()` は、`Ctrl+C` が押されると**すぐに ROS 2 の通信を閉じる**ように作られている。
頼みは届いても、返事を待つ手段がもう無い。

<details>
<summary>ヒント 2：通信を閉じさせない</summary>

`rclpy.init()` に `signal_handler_options=SignalHandlerOptions.NO` を渡すと、`Ctrl+C` で通信を閉じなくなる。
Python のふつうの `KeyboardInterrupt` だけが起きる（`SignalHandlerOptions` は `rclpy.signals` にある）。

代わりに、最後に自分で `rclpy.shutdown()` を呼んで閉じる。

</details>

### 5.4 確かめる

**期待される結果（ブラウザ）:** `Ctrl+C` を押すと、亀が途中で止まる。

**期待される結果（ターミナル C、例）:**

```
^C[INFO] [...] [turtle1.move_to_client]: cancel...
[INFO] [...] [turtle1.move_to_client]: canceling=1
```

**期待される結果（ターミナル B、例）:**

```
[INFO] [...] [turtle1.move_to_server]: cancel requested
[INFO] [...] [turtle1.move_to_server]: canceled at 1.35
```

### 5.5 わざと応じないサーバにする

`move_to_server.py` の `ActionServer(...)` から、`cancel_callback=…` を消して動かし直し、同じことを試す。

**期待される結果:** `canceling=0` になり、亀は止まらない。

**`cancel_callback` を書かないと、「やめて」は必ず断られる。** 途中でやめられるかは、サーバを作る人が決めることである。
（`goal_callback` は逆で、書かないと必ず引き受ける。）

確かめたら、元に戻す。

---

## Step 6 仕事を断る

### 6.1 仕事の途中で、次を頼む

Step 5 までのサーバは、何を頼まれても引き受ける。`/reset` の後、**2 つ続けて**頼んでみる。

**ターミナル C** で遠くへ頼む。

```bash
ros2 run sim_nodes_py move_to_client 9.0 9.0 --ros-args -r __ns:=/turtle1
```

動いている間に、**4 枚目のターミナル**（`./scripts/sh.sh` → `source install/setup.bash`）で、逆の方向へ頼む。

```bash
ros2 run sim_nodes_py move_to_client 2.0 2.0 --ros-args -r __ns:=/turtle1
```

**期待される結果（ブラウザ）:** 亀は途中で向きを変え、**どちらにも着かずに**、小刻みに向きを変え続ける。

**期待される結果（ターミナル）:** どちらの残りの距離も、途中から変わらなくなる。

2 つの実行コールバックが**同時に**動き、別々の指令を 1 匹の亀に送り合っている。
Step 3 で同時に動かせるようにしたので、こういうことも起きるようになった。

両方のクライアントを `Ctrl+C` で止める。

### 6.2 条件

`move_to_server.py` の `goal_callback` に、断る条件を足す。断るときは、理由を WARN で出す。

| # | 断る場合 |
|:-:|---|
| 1 | まだ一度も位置が届いていない |
| 2 | `x` か `y` が 0.0〜11.0 の外にある（画面の外） |
| 3 | **すでに仕事をしている** |

<details>
<summary>ヒント：仕事中かどうか</summary>

`self` に真偽の印を 1 つ持つ。**引き受けると決めたその場で**（`goal_callback` の中で）真にする。
実行コールバックに入ってからでは、その間に来た次の頼みを引き受けてしまうことがある。

偽に戻すのは、実行コールバックが終わるときである。成功・キャンセル・エラーのどれで終わっても
必ず戻るように、`try` と `finally` を使う。

</details>

### 6.3 確かめる

画面の外を頼む。

```bash
ros2 action send_goal /turtle1/move_to sim_interfaces/action/MoveTo "{x: 20.0, y: 5.0}"
```

**期待される結果（ターミナル C、最後の行）:** Feedback も Result も無く、すぐに終わる。

```
Goal was rejected.
```

6.1 をもう一度試す。

**期待される結果:** 後から頼んだほうは断られ、**先に頼んだほうは最後まで進む**。

```
[ERROR] [...] [turtle1.move_to_client]: goal rejected
```

仕事が終わった後なら、また引き受けてもらえることも確かめる。引き受けてもらえなければ、印を戻し忘れている。

### 6.4 ほかのやり方

| 次の頼みが来たとき | 例 |
|---|---|
| **新しいほうを断る** | この演習 |
| **前の仕事を打ち切り、新しいほうを始める** | P03 で見た turtlesim の `rotate_absolute` |
| 順番に全部こなす | 倉庫の搬送のように、頼みを捨てられないとき |

正解は 1 つではない。**決めておかないと、6.1 のように混ざる**ことが大事である。

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

`move_to_client` で亀が目標まで動き、**移動中に残りの距離が流れ**、`Ctrl+C` で止めると
**サーバ側でキャンセルされる**ことが確かめられ、次の 5 問に答えられたら、P12 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. Step 3 で、残りの距離が変わらなかったのはなぜか。`time.sleep()` の間に、位置が更新されないのはなぜか。
2. クライアントを `Ctrl+C` で止めるだけでは、亀が止まらなかった。止めるには、何が要るか。サーバ側とクライアント側の両方を答えよ。
3. `succeed()` を呼び忘れて、`success` を真にした Result だけを返した。クライアントが受け取る `status` は何になるか。
4. `goal_callback` の中で、亀が着くまで待ってから `ACCEPT` を返す書き方は、なぜよくないか。
5. 「亀の位置を 1 回だけ尋ねる」のは、サービスとアクションのどちらで作るべきか。それはなぜか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 残りの距離が変わらず、キャンセルも効かない | `rclpy.spin(node)` のまま | Step 3.4 |
| クライアントが、サーバを待ち続ける | 名前空間が違うか、サーバが動いていない | `ros2 action list` で名前を見比べる |
| `canceling=0` になる | `cancel_callback` を書いていないか、もう仕事が終わっている | Step 5.5 |
| 「やめて」に応じたログは出るのに、亀が止まらない | 実行コールバックで `is_cancel_requested` を見ていない | 繰り返しのたびに確かめる。応じるのと、実際に止めるのは別である |
| クライアントの `Ctrl+C` が効かない | サーバが固まっていて、返事が来ない | もう一度 `Ctrl+C` を押し、サーバを直す |
| WARN `Goal state not set, assuming aborted` | `succeed()`・`canceled()`・`abort()` のどれも呼んでいない | 結果を返す前に必ず 1 つ呼ぶ。サーバを途中で止めたときにも出るが、それは問題ない |
| サーバが `Assertion ... 'MoveTo_Result' ... failed` のような文で落ちる | 実行コールバックが、Result を返していない | どの終わり方でも `return` で返す |
| `Assertion 'PyFloat_Check(field)' failed` で落ちる | 小数のところに、文字列か `int` を入れている | `float()` で直す |
| サーバが CPU を使い切る | 繰り返しの中で待っていない | `time.sleep(0.1)` を入れる |
| WARN `Ignoring unexpected goal response` が出て、すぐに `status` 0 で終わる | **同じ名前のサーバが 2 つ動いている** | `ros2 action info /turtle1/move_to` で数を見て、余分なほうを止める |
| 仕事中のサーバを `Ctrl+C` で止めると、`RCLError` などの長い表示が出る | 動いている最中に通信が閉じた | 終わるときだけなら、気にしなくてよい |
| 一度キャンセルすると、二度と引き受けてもらえない | 仕事中の印を戻していない | `finally` で戻す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `rclpy.spin()` はコールバックを 1 つずつ動かす。実行コールバックが終わるまで、`pose` のコールバックに順番が
   回らない。`time.sleep()` は、場所をふさいだまま待つだけで、順番を譲らない。
2. クライアント側は、`cancel_goal_async()` で「やめて」と**頼む**。サーバ側は、`cancel_callback` で応じ、
   実行コールバックの中で `is_cancel_requested` を見て、**自分で亀を止める**。
3. 6（`STATUS_ABORTED`、失敗）になる。`success` は真のまま届くので、食い違う。
   「どう終わったか」を決めるのは、Result の中身ではなく `succeed()` などの呼び出しである。
4. 頼んだ側は、引き受けてもらえたかどうかを、着くまで知ることができない。Feedback もキャンセルも、
   引き受けた後のものなので使えない。時間のかかる仕事は、実行コールバックに書く。
5. サービス。すぐに答えられ、途中経過もやめることも要らない。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす 2 つのノードと、固まる版・キャンセルを頼まない版・書き忘れた版などをコンテナの一時的なワークスペースで動かし、残りの距離・キャンセルの届き方・拒否・2 つ同時に頼んだときの動き・エラー文を確認済み（turtlesim 1.8.4、rclpy 7.1.12。コードは載せない方針のため省略）。`Ctrl+C` は、疑似端末にキーを送って確かめた。`MultiThreadedExecutor` だけで直ることは、動作と rclpy のソース（実行コールバックは、コールバックグループに属さないタスクとして動く）の両方で確認した。亀の動きは位置と速さの値で確認したため、ブラウザの画面と PyCharm での操作は未確認 |
