# P08 サービスのサーバとクライアント ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 3 時間 |
| 使うもの | turtlesim、`rclpy`、エディタ（PyCharm）、ブラウザ（noVNC） |
| 作るもの | 亀を 3 匹増やす `spawn_client` と、2 匹の亀の距離を答える `distance_server` |
| 前提 | [P06](P06_pub_sub_timer.md) まで進めた `sim_nodes_py` パッケージ |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P08 |
| 対応する公式チュートリアル | Writing a simple service and client (Python) |

**目的:** 「頼む → 返事が来る」形の通信を、**固まらない書き方**で書けるようになる。
P03 でコマンドから行ったことを、今度はノードにやらせる。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4、rclpy 7.1.12）で、
条件を満たすノードを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 頼む側と答える側](#step-1-頼む側と答える側)
2. [Step 2 spawn_client を書く](#step-2-spawn_client-を書く)
3. [Step 3 亀を増やす](#step-3-亀を増やす)
4. [Step 4 わざと固まらせる](#step-4-わざと固まらせる)
5. [Step 5 distance_server を書く](#step-5-distance_server-を書く)
6. [Step 6 距離を尋ねる](#step-6-距離を尋ねる)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る |
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | 自分のノードを動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

---

## Step 1 頼む側と答える側

サービスには、2 つの役がある。

| 役 | すること | この演習で書くもの |
|---|---|---|
| **クライアント** | 頼んで、返事を待つ | `spawn_client` |
| **サーバ** | 頼まれるのを待ち、答えを返す | `distance_server` |

`spawn_client` が頼む相手は、turtlesim が持っている `/spawn` である。

```mermaid
flowchart LR
    SC["spawn_client<br/>（クライアント）"] -->|"リクエスト：位置と名前"| TS["turtlesim<br/>（/spawn のサーバ）"]
    TS -->|"レスポンス：付いた名前"| SC
classDef default fill:#000,stroke:#fff,color:#fff
class SC,TS default
```

`/spawn` の型は、[P03](P03_services_params_actions.md) で調べた `turtlesim/srv/Spawn` である。
忘れていたら、**ターミナル C** で確かめる。

```bash
ros2 interface show turtlesim/srv/Spawn
```

**期待される結果:**

```
float32 x
float32 y
float32 theta
string name # Optional.  A unique name will be created and returned if this is empty
---
string name
```

P03 で見たとおり、同じ名前の亀がすでにいると、返事の `name` が**空**になる。この性質を Step 2 で使う。

---

## Step 2 spawn_client を書く

### 2.1 条件

内側の `sim_nodes_py/` に **`spawn_client.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`spawn_client`** にする |
| 2 | **`/spawn`** に頼んで、下の表の 3 匹を**順番に**増やす |
| 3 | 相手（`/spawn`）が見つかるまで待つ。**待っている間、1 秒ごとに**「待っている」と INFO のログに出す |
| 4 | 1 匹ごとに返事を確かめ、増えたら名前を INFO で、**断られたら WARN で**ログに出す |
| 5 | 3 匹の返事を受け取ったら、**自分で終わる** |
| 6 | 待っている間に `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

| 名前 | x | y |
|---|:-:|:-:|
| `turtle2` | 2.0 | 2.0 |
| `turtle3` | 9.0 | 2.0 |
| `turtle4` | 9.0 | 9.0 |

`turtlesim` への `<depend>` は、P06 で `package.xml` に書いてある。

### 2.2 使う API

| API | 役割 |
|---|---|
| `from turtlesim.srv import Spawn` | サービスの型を取り込む。`srv` であることに注意する |
| `create_client(型, サービス名)` | 頼む口を作って返す（`Node` のメソッド） |
| `wait_for_service(timeout_sec=秒)` | 相手が見つかるまで待つ。見つかれば `True`、時間切れなら `False`（頼む口のメソッド） |
| `Spawn.Request()` | 空のリクエストを作る。フィールドに値を入れて使う |
| `call_async(リクエスト)` | 頼む。返事は待たず、**Future** を返す（頼む口のメソッド） |
| `rclpy.spin_until_future_complete(ノード, future)` | 返事が届くまでノードを動かす |
| `future.result()` | 届いた返事を取り出す |

**Future は「後で返事が入る箱」**である。頼んだ直後は空で、返事が届くと中身が入る。

```mermaid
%%{ init: { "theme": "base", "themeVariables": {
  "background": "#000000", "mainBkg": "#000000",
  "textColor": "#ffffff", "lineColor": "#ffffff",
  "actorBkg": "#000000", "actorTextColor": "#ffffff",
  "actorLineColor": "#ffffff", "noteBkgColor": "#000000",
  "noteTextColor": "#ffffff", "noteBorderColor": "#ffffff" } } }%%
sequenceDiagram
    participant C as spawn_client
    participant S as turtlesim
    C->>S: call_async（頼む）
    Note over C: Future を受け取る（まだ空）
    Note over C: spin_until_future_complete
    S-->>C: 返事
    Note over C: result() で取り出す
```

### 2.3 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：全体の形</summary>

これまでのノードと違い、**`rclpy.spin()` を呼ばない**。用が済んだら終わるノードだからである。

- クラスには、頼む口を作る `__init__` と、「1 匹分を頼んで Future を返す」メソッドを置く
- `main` で「相手を待つ → 頼む → 返事を待つ → 結果をログに出す」を順に行う

</details>

<details>
<summary>ヒント 2：相手を待つ</summary>

`wait_for_service(timeout_sec=1.0)` は、見つからなければ 1 秒で `False` を返す。
「`False` の間、ログを出して繰り返す」`while` にすると、条件 3 になる。

</details>

<details>
<summary>ヒント 3：1 匹分の流れ</summary>

1. リクエストを作り、`x`・`y`・`name` を入れる（`x` と `y` は小数。`2` ではなく `2.0`）
2. `call_async` で頼み、Future を受け取る
3. `spin_until_future_complete` で返事を待つ
4. `result()` で返事を取り出し、`name` が空かどうかを見る

3 匹分は、位置と名前の並びを用意して `for` で繰り返す。

</details>

<details>
<summary>ヒント 4：Ctrl+C で静かに終わる</summary>

考え方は P06 のヒント 5 と同じである。違いは、`try` で囲む範囲である。
相手を待つ `while` の間にも押されるので、**待つところから**囲む。

</details>

<details>
<summary>ヒント 5：お手本を読む</summary>

足し算を頼むクライアントが、コンテナに入っている。

```bash
cat /opt/ros/jazzy/lib/python3.12/site-packages/examples_rclpy_minimal_client/client_async_member_function.py
```

返事を待つところが、`spin_until_future_complete` ではなく `spin_once` の繰り返しになっている。していることは同じである。

</details>

---

## Step 3 亀を増やす

### 3.1 動かす

`setup.py` に `spawn_client` を登録し、**ターミナル C** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

**ターミナル B** で動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py spawn_client
```

**期待される結果**

- **ターミナル B（文言は自分で書いたもの）:** 3 行出て、プロンプトに戻る

  ```
  [INFO] [...] [spawn_client]: spawned: turtle2
  [INFO] [...] [spawn_client]: spawned: turtle3
  [INFO] [...] [spawn_client]: spawned: turtle4
  ```

- **ターミナル A:** 増えた亀の位置が 3 行出る

  ```
  [INFO] [...] [turtlesim]: Spawning turtle [turtle2] at x=[2.000000], y=[2.000000], theta=[0.000000]
  ```

- **ブラウザ:** 左下・右下・右上に亀が増え、全部で 4 匹になる

> 💡 turtlesim が動いていても、最初に「待っている」のログが数行出ることがある。
> 相手を見つけるまでに少し時間がかかるためで、異常ではない。

### 3.2 もう一度動かす

同じコマンドを、もう一度打つ。

**期待される結果（ターミナル B）:** 3 匹とも断られ、WARN になる。

```
[WARN] [...] [spawn_client]: failed: turtle2
[WARN] [...] [spawn_client]: failed: turtle3
[WARN] [...] [spawn_client]: failed: turtle4
```

**期待される結果（ターミナル A）:** `A turtle named [turtle2] already exists` のエラーが 3 行出る。

**断られても、返事は届いている。** 通信としては成功なので、例外は起きない。
**返事の中身を見ないと、失敗に気づけない。** 条件 4 はこのためにある。

### 3.3 相手より先に起動する

**ターミナル A** の turtlesim を `Ctrl+C` で止めてから、**ターミナル B** で動かす。

```bash
ros2 run sim_nodes_py spawn_client
```

**期待される結果（ターミナル B）:** 1 秒ごとに「待っている」のログが出続ける。

```
[INFO] [...] [spawn_client]: waiting for /spawn ...
[INFO] [...] [spawn_client]: waiting for /spawn ...
```

そのまま、**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**期待される結果（ターミナル B）:** 数秒以内に 3 匹を増やして、終わる。

ノードを起動する順番は、いつも決まっているとは限らない。待つようにしておけば、**順番を気にしなくてよくなる**。

---

## Step 4 わざと固まらせる

**この演習で一番大事な失敗を、自分で起こしておく。**

`call_async` のほかに、**`call`** という似た名前のメソッドがある。
返事が届くまで待って、返事そのものを返す。`spin_until_future_complete` も要らず、こちらのほうが簡単に見える。

### 4.1 予想して、書き換える

`spawn_client.py` の `call_async` を `call` に変える。返ってくるのは Future ではなく返事なので、
返事を待つ行と `result()` は通らないようにする。`call` の**前と後**に、ログを 1 行ずつ足しておく。

**何が起きるか**を予想してから、次へ進む。

### 4.2 動かす

亀を最初の状態に戻す（**ターミナル C**）。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

**ターミナル B** で動かす（コードだけの変更なので、ビルドは要らない）。

```bash
ros2 run sim_nodes_py spawn_client
```

**期待される結果**

- **ブラウザ:** `turtle2` は**増える**。`turtle3` と `turtle4` は、いつまで待っても増えない
- **ターミナル B:** `call` の**前**のログだけが出て、そこで止まる。エラーは出ない

`Ctrl+C` で止める。

**なぜか。** 頼みは相手に届き、相手は返事も返している。しかし、**返事を受け取る人がいない**。
届いた返事を取り込むのは `spin` の仕事なのに、`call` のところで止まっているので、誰も `spin` をしていない。

```mermaid
flowchart TB
    A["call：返事が来るまで動かない"] --> B["spin が動けない"]
    B --> C["届いた返事を取り込めない"]
    C --> A
classDef default fill:#000,stroke:#fff,color:#fff
class A,B,C default
```

> **`call` は使わず、`call_async` を使う。**

同じことは、タイマや受信で呼ばれる関数の中で `call` を使っても起きる。
`rclpy.spin()` は、その関数が終わるまで次へ進めないためである。関数の中から頼んで返事を受け取る方法は、P13 で扱う。

**確かめたら、元に戻す。** もう一度 Step 3.1 のとおりに 3 匹が増えることを確かめる
（断られるときは、4.2 の `/reset` を先に打つ）。

---

## Step 5 distance_server を書く

今度は、頼まれる側を書く。**`turtle1` と `turtle2` がどれだけ離れているか**を答えるサービスである。

### 5.1 型を選ぶ

サービスを作るには型が要る。自分で型を作る方法は P10 で学ぶので、ここでは標準の
`std_srvs/srv/Trigger` を借りる。**ターミナル C** で中身を見る。

```bash
ros2 interface show std_srvs/srv/Trigger
```

**期待される結果:**

```
---
bool success   # indicate successful run of triggered service
string message # informational, e.g. for error messages
```

`---` の上が空なので、頼むときに渡すものは無い。返事は「うまくいったか」と「文字列」の 2 つである。
距離は数だが、入れる場所が無いので、**文字列にして `message` に入れる**。

### 5.2 条件

内側の `sim_nodes_py/` に **`distance_server.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`distance_server`** にする |
| 2 | **`/turtle1/pose`** と **`/turtle2/pose`** を受け取り、**最新の位置を覚えておく** |
| 3 | **`/turtle_distance`** という名前で、`std_srvs/srv/Trigger` のサービスを出す |
| 4 | 両方の位置が分かっていれば、`success` を `True`、`message` を**小数点以下 2 桁の距離**にして返す |
| 5 | どちらかの位置をまだ受け取っていなければ、`success` を `False` にし、`message` に理由を書いて返す |
| 6 | 答えるたびに、返した内容を INFO のログに出す |
| 7 | `Ctrl+C` で止めたとき、エラーの表示を出さずに終わる |

新しく使う型のパッケージ `std_srvs` の `<depend>` を、`package.xml` に書き足す（P06 の Step 1 と同じ）。

### 5.3 使う API

| API | 役割 |
|---|---|
| `from std_srvs.srv import Trigger` | サービスの型を取り込む |
| `create_service(型, サービス名, 関数)` | 頼まれるたびに関数を呼ぶ（`Node` のメソッド） |
| `math.hypot(横の差, 縦の差)` | 2 点の距離を計算する（Python 標準の `math`） |

`create_service` に渡す関数は、`self` のほかに **引数を 2 つ**受け取る。

| 引数 | 中身 |
|---|---|
| 1 つ目（`request`） | 頼まれた内容。`Trigger` では使わない |
| 2 つ目（`response`） | 空の返事。**ここに値を入れて、`return` で返す** |

### 5.4 ヒント

<details>
<summary>ヒント 1：全体の形</summary>

P06 の `pose_logger` に、サービスを 1 つ足した形である。`main` は `rclpy.spin()` を呼ぶ、いつもの形に戻る。
頼まれるのを待ち続けるノードだからである。

</details>

<details>
<summary>ヒント 2：位置を覚えておく</summary>

位置が届くのと、距離を尋ねられるのは、**別のとき**である。

- `__init__` で、2 匹分の変数を `None`（まだ無い）にしておく
- 位置が届いたら、その変数に入れる。することはこれだけである
- 尋ねられたら、変数を見て計算する

受け口は 2 つ要る。呼ばれる関数も、亀ごとに分けるのが簡単である。

</details>

<details>
<summary>ヒント 3：まだ分からないとき</summary>

変数が `None` かどうかを、計算の前に調べる。調べずに計算すると、
`turtle2` がいないときに尋ねられただけで、ノードが落ちる。

</details>

<details>
<summary>ヒント 4：お手本を読む</summary>

```bash
cat /opt/ros/jazzy/lib/python3.12/site-packages/examples_rclpy_minimal_service/service_member_function.py
```

</details>

---

## Step 6 距離を尋ねる

### 6.1 動かす

`setup.py` に `distance_server` を登録し、**ターミナル C** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

亀を最初の状態（`turtle1` だけ）に戻す。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

**ターミナル B** で動かす。

```bash
ros2 run sim_nodes_py distance_server
```

**期待される結果:** 何も出ずに、頼まれるのを待つ。

**ターミナル C** で、サービスが増えていることを確かめる。

```bash
ros2 service type /turtle_distance
```

**期待される結果:**

```
std_srvs/srv/Trigger
```

### 6.2 まだ答えられないとき

`turtle2` がいないまま尋ねる。

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（`message` は自分で書いたもの）:**

```
waiting for service to become available...
requester: making request: std_srvs.srv.Trigger_Request()

response:
std_srvs.srv.Trigger_Response(success=False, message='pose not received yet')
```

落ちたり黙ったりせず、**「答えられない」と返事をしている**。

### 6.3 答えられるとき

Step 2 の `spawn_client` で亀を増やす（**ターミナル C**。初めてなら先に `source install/setup.bash`）。

```bash
ros2 run sim_nodes_py spawn_client
```

`turtle1` は（5.54, 5.54）、`turtle2` は（2.0, 2.0）にいる。**距離はおよそいくつか**を計算してから尋ねる。

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（最後の行）:**

```
std_srvs.srv.Trigger_Response(success=True, message='5.01')
```

`turtle1` を `turtle2` の真上に移して、もう一度尋ねる。

```bash
ros2 service call /turtle1/teleport_absolute turtlesim/srv/TeleportAbsolute "{x: 2.0, y: 5.0, theta: 0.0}"
```

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（最後の行）:** `message='3.00'` になる。

### 6.4 亀を消してから尋ねる

`turtle2` を消す。

```bash
ros2 service call /kill turtlesim/srv/Kill "{name: 'turtle2'}"
```

**もういない亀との距離を尋ねると、何が返ってくるか。** 予想してから打つ。

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（最後の行）:**

```
std_srvs.srv.Trigger_Response(success=True, message='3.00')
```

**いない亀との距離を、`success=True` で答えてしまう。** 覚えているのは「最後に届いた位置」であり、
届かなくなったことには気づいていない。条件どおりに書けていても、こうなる。

> **覚えておいた値は、古くなっているかもしれない。** 実際のロボットでは、センサが止まったのに
> 最後の値で動き続けると危ない。届いた時刻も覚えておき、古すぎれば「答えられない」と返すのが基本である。

余力があれば、「最後に届いてから 1 秒より長くたっていたら `success=False` にする」を自分で足してみる。
時刻は `self.get_clock().now()` で取れる。

終わったら、**ターミナル A と B** を `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、`spawn_client` で亀を 3 匹増やせれば、P08 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `call_async` で頼んだ直後に `future.result()` を呼ぶと、返事は取り出せるか。
2. `call` に変えたとき、亀は増えたのにプログラムが進まなかった。なぜか。
3. 同じ名前の亀を頼んで断られたとき、例外は起きたか。どうやって失敗に気づいたか。
4. `spawn_client` は `rclpy.spin()` を呼ばず、`distance_server` は呼ぶ。この違いはどこから来るか。
5. 距離を `message` に文字列で入れた。頼んだ側が距離を計算に使いたいとき、何が不便か。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 「待っている」のログが止まらない | turtlesim が動いていないか、サービス名が違う | `ros2 service list` に `/spawn` があるか見る |
| 何も出ないまま進まない | 相手を待たずに頼んだか、`call` を使っている | `wait_for_service` を先に呼ぶ。`call_async` を使う |
| `'NoneType' object has no attribute 'name'` | 返事が届く前に `result()` を呼んでいる | `spin_until_future_complete` を挟む |
| `call_async` のところで、説明の無い `TypeError` | `Spawn.Request` の後ろの `()` が無い | `Spawn.Request()` にする |
| `Service classes can not be instantiated` | `Spawn()` と書いている | `Spawn.Request()` にする |
| ``Assertion `PyFloat_Check(field)' failed.`` で落ちる | `x` か `y` に整数を入れている | `2` を `2.0` に直す |
| すべて WARN になる | 同じ名前の亀がもういる | `/reset` で最初の状態に戻す |
| `missing 2 required positional arguments: 'request' and 'response'` | `create_service` に渡す関数の名前に `()` を付けている | `()` を取る |
| 尋ねた側が待ち続け、サーバが `send_response` を含む `TypeError` で落ちる | 関数の最後に `return` が無い | `response` を返す |
| 尋ねた側が待ち続け、サーバが ``Assertion `PyUnicode_Check(field)' failed.`` で落ちる | `message` に数を入れている | f 文字列で文字列にする |
| `turtle2` がいるのに `success=False` のまま | トピック名が違う | `ros2 node info /distance_server` の `Subscribers` を見る |

> 💡 **尋ねた側が待ち続けるときは、サーバのターミナルを見る。** サーバが落ちても、尋ねた側には何も知らされない。

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. 取り出せない（`None` になる）。頼んだだけで、返事はまだ届いていない。
   `spin_until_future_complete` で届くのを待ってから取り出す。
2. 頼みは届いて亀は増えたが、返事を取り込めなかったため。返事を取り込むのは `spin` の仕事で、
   `call` で止まっている間は誰も `spin` をしていない。
3. 起きない。返事は正常に届いており、`name` が空だったことで気づいた。
   turtlesim 側のログを見なくても分かるように、返事の中身を確かめる。
4. 役の違いから来る。クライアントは用が済めば終わる。サーバは、いつ頼まれるか分からないので待ち続ける。
5. 文字列を数に戻す手間がかかり、数でない文字列（理由の文）が入っていることもある。
   `float64 distance` のようなフィールドを持つ型があれば、そのまま使える。自分の型は P10 で作る。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。条件を満たす 2 つのノードと、失敗例のノードをコンテナの一時的なワークスペースで動かし、返事・ログ・エラー文・`call` で固まること・`/kill` の後に古い距離が返ることを確認済み（turtlesim 1.8.4、rclpy 7.1.12。コードは載せない方針のため省略）。亀が増えたことは画面ではなく turtlesim のログで確認したため、ブラウザの見え方と、PyCharm での操作は未確認。6.4 の発展課題（届いた時刻を覚える）も、`/kill` の後に `success=False` になることを確認済み |
