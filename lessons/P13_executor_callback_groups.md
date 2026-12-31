# P13 Executor とコールバックグループ ★4

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★4 / 5 時間 |
| 使うもの | turtlesim、P08 の `distance_server`、`rclpy`、エディタ（PyCharm） |
| 作るもの | 固まるノード `deadlock_demo` と、それを直した `deadlock_fixed` |
| 前提 | [P08](P08_service_client.md) の `distance_server` が動くこと。[P12](P12_action_server_client.md) の `move_to_server` を書いてあること |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P13 |
| 対応する公式チュートリアル | Concepts — Executors（チュートリアルは C++ が中心） |

**目的:** `rclpy.spin()` の中で何が起きているかを理解し、**固まるノードを自分で直せる**ようになる。

P08 では「`call` を使うと固まる」、P12 では「`MultiThreadedExecutor` にすると直る」と、理由を後回しにしてきた。
その理由が、この演習ですべてつながる。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（rclpy 7.1.12）で、条件を満たすノードを動かして確かめた。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 固まるノードを書く](#step-1-固まるノードを書く)
2. [Step 2 固まったノードを外から見る](#step-2-固まったノードを外から見る)
3. [Step 3 spin の中で何が起きているか](#step-3-spin-の中で何が起きているか)
4. [Step 4 直す](#step-4-直す)
5. [Step 5 async と await で直す](#step-5-async-と-await-で直す)
6. [Step 6 固まらなくても止まっている](#step-6-固まらなくても止まっている)
7. [Step 7 P12 に戻る](#step-7-p12-に戻る)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim を動かす（起動したら触らない） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | `distance_server` を動かす（起動したら触らない） |
| **ターミナル C** | Mac で `./scripts/sh.sh` | この演習で書くノードを動かす |
| **ターミナル D** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。この演習は、亀の画面を見なくても進められる。

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル D** で、2 匹目の亀を出す。

```bash
ros2 service call /spawn turtlesim/srv/Spawn "{x: 2.0, y: 2.0, theta: 0.0, name: 'turtle2'}"
```

**ターミナル B** で、P08 の `distance_server` を動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py distance_server
```

**ターミナル D** で、答えが返ることを確かめる。

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（最後の行）:** 中央の `turtle1` と、左下の `turtle2` の距離が返る。

```
std_srvs.srv.Trigger_Response(success=True, message='5.01')
```

---

## Step 1 固まるノードを書く

### 1.1 作るもの

**「頼まれたら、別のサービスに頼んで、その返事を使って答える」**ノードである。実際のロボットでもよく出てくる形である。

```mermaid
flowchart LR
    U["ros2 service call"] -->|"1. turtle_report"| D["deadlock_demo"]
    D -->|"2. turtle_distance"| S["distance_server"]
    S -->|"3. 距離"| D
    D -->|"4. 報告"| U
classDef default fill:#000,stroke:#fff,color:#fff
class U,D,S default
```

### 1.2 条件

内側の `sim_nodes_py/` に **`deadlock_demo.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`deadlock_demo`** にする |
| 2 | **`turtle_report`** という名前で、`std_srvs/srv/Trigger` のサービスを出す |
| 3 | 頼まれたら、**`turtle_distance`** に **`call`**（`call_async` ではない）で頼み、返ってきた距離を `message` に入れて答える |
| 4 | `call` の直前に `before call`、直後に `after call` と、INFO のログを出す |
| 5 | **0.5 秒ごと**のタイマで、`beat 1`・`beat 2`・… と数えるログを出す |
| 6 | 起動したときに、`turtle_distance` のサーバが見つかるまで待つ（P08 の `wait_for_service`） |
| 7 | `main` は、いつもの `rclpy.spin()` の形にする |

条件 5 は、**ノードが生きているかを見るための「脈」**である。

`setup.py` に実行コマンドを足して、**ターミナル D** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

<details>
<summary>ヒント：組み立て方</summary>

新しく覚えることは無い。P08 の `distance_server`（サービスを出す）に、P08 の `spawn_client`（頼む）と、
P06 のタイマを足した形である。クライアントは `__init__` で作って `self` に入れておく。

`call` は Future ではなく、**返事そのもの**を返す。そのまま `.success` と `.message` を使える。

</details>

### 1.3 固まらせる

**ターミナル C** で動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py deadlock_demo
```

`beat` が 0.5 秒ごとに増えていくことを確かめてから、**ターミナル D** で頼む。

```bash
ros2 service call /turtle_report std_srvs/srv/Trigger
```

**期待される結果**

- **ターミナル D:** `requester: making request: …` まで出て、返事が来ない
- **ターミナル C:** `before call` が出たところで、**`beat` も止まる**。エラーは出ない

```
[INFO] [...] [deadlock_demo]: beat 5
[INFO] [...] [deadlock_demo]: before call
```

- **ターミナル B:** `distance_server` は**答えた**とログに出している

P08 の Step 4 と同じで、返事は届いているのに受け取る人がいない。このように、
**お互いが相手の終わりを待って動けなくなること**を**デッドロック**という。

**ターミナル D** だけ `Ctrl+C` で止める。**ターミナル C はそのままにしておく。**

---

## Step 2 固まったノードを外から見る

実際の開発では、ノードは「固まりました」とは教えてくれない。外から見て気づく練習をする。

**ターミナル D** で、順に打つ。

```bash
ros2 node list
```

```bash
ros2 service list
```

**期待される結果:** **どちらも正常に見える。** `/deadlock_demo` も `/turtle_report` も一覧に出る。

```bash
ros2 param get /deadlock_demo use_sim_time
```

**期待される結果:** 何も表示されず、返ってこない。`Ctrl+C` で止める。

| 確かめ方 | 固まっていると | 理由 |
|---|---|---|
| `ros2 node list`・`node info`・`service list` | **正常に見える** | 名前の一覧は通信の仕組みが持っていて、ノードの `spin` を使わない |
| `ros2 param get <ノード> use_sim_time` | **返ってこない** | パラメータもサービスで読み書きする（P09）。答えるのはノードの `spin` |
| `ros2 service call` | **返ってこない** | 同じ |
| ノードのログ | 途中で止まる | タイマも `spin` が動かしている |

> **「一覧には出るのに、`param get` が返ってこない」なら、そのノードは固まっている。**
> どのノードも `use_sim_time` を持っているので、このコマンドはどのノードにも使える。

**ターミナル C** を `Ctrl+C` で止める。

---

## Step 3 spin の中で何が起きているか

### 3.1 Executor：人手

`rclpy.spin()` の中では、**Executor** という係が次を繰り返している。

1. 届いたもの（トピック・頼み・返事・タイマの時刻）を探す
2. 担当の関数（コールバック）を呼ぶ
3. 終わったら 1 に戻る

いつもの `rclpy.spin()` は **`SingleThreadedExecutor`** を使う。**働く人は 1 人**で、関数を 1 つずつ順番に呼ぶ。
`call` で待っている間、その 1 人が動けないので、返事を取り込む人がいない。

**`MultiThreadedExecutor`** は、働く人を何人も用意する。

### 3.2 コールバックグループ：同時にやってよいという許可

人が増えても、勝手に同時に動くわけではない。どの関数も必ず**コールバックグループ**に入っていて、
**同じグループの中で同時に動いてよいか**が決まっている。

| 種類 | 同じグループの関数を同時に |
|---|---|
| `MutuallyExclusiveCallbackGroup` | 動かして**はいけない**（1 つずつ） |
| `ReentrantCallbackGroup` | 動かして**よい**（同じ関数どうしでもよい） |

- **別のグループどうし**なら、種類に関係なく同時に動いてよい
- 何も指定しなければ、**ノードの全部が、同じ 1 つの `MutuallyExclusiveCallbackGroup` に入る**

「頼んだ返事を受け取る」のも、クライアントのグループに入った仕事の 1 つである。

### 3.3 予想する

直し方を 4 とおり考える。**どれで固まらなくなるか**を予想して、表に書き込んでから Step 4 に進む。

| | グループは指定しない | クライアントだけ別のグループ |
|---|:-:|:-:|
| `SingleThreadedExecutor` | 固まる（Step 1） | ？ |
| `MultiThreadedExecutor` | ？ | ？ |

---

## Step 4 直す

### 4.1 条件

`deadlock_demo.py` を写して **`deadlock_fixed.py`** を作る。**`deadlock_demo.py` は固まるまま残す。**

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は **`deadlock_fixed`** にする |
| 2 | サービスの名前・返事の内容・ログは `deadlock_demo` と同じにする |
| 3 | `call` は使い続ける（`call_async` に変えない） |
| 4 | 頼まれたら、固まらずに答える |

`setup.py` に足してビルドする。同じ名前のサービスを出すので、**2 つのノードを同時に動かさない**。

### 4.2 使う API

| API | 役割 |
|---|---|
| `from rclpy.executors import MultiThreadedExecutor` | 取り込む |
| `MultiThreadedExecutor()` | 働く人が複数の Executor を作る |
| `executor.add_node(node)` | 担当するノードを渡す |
| `executor.spin()` | `rclpy.spin(node)` の**代わりに**呼ぶ |
| `from rclpy.callback_groups import MutuallyExclusiveCallbackGroup` | 取り込む（`ReentrantCallbackGroup` も同じ場所にある） |
| `create_client(…, callback_group=グループ)` | クライアントを入れるグループを指定する。`create_service`・`create_timer`・`create_subscription` にも同じ指定ができる |

### 4.3 試す 1：Executor だけ変える

グループは触らず、`main` だけを `MultiThreadedExecutor` にする。

<details>
<summary>ヒント：main の形</summary>

ノードを作った後に、Executor を作り、ノードを渡し、Executor のほうの `spin()` を呼ぶ。
`try` / `except` / `finally` の形はいつもと同じでよい。

**`rclpy.spin(node)` を残さない。** 残っていると、作った Executor は使われず、いつもの 1 人のほうが動く。

</details>

**ターミナル C** で動かし、**ターミナル D** で頼む。

```bash
ros2 run sim_nodes_py deadlock_fixed
```

```bash
ros2 service call /turtle_report std_srvs/srv/Trigger
```

**期待される結果:** **まだ固まる。** `before call` の後、`beat` も止まる。

人は増えたが、サービスの関数も、返事の受け取りも、タイマも、**同じグループに入ったまま**である。
サービスの関数が終わるまで、ほかの人は手を出してはいけない。

> 💡 この状態で **ターミナル C** を `Ctrl+C` で止めると、**1 回では終わらない**。もう 1 回押すと、
> `KeyboardInterrupt` を含む表示を出して終わる。待ち続けている人が残っているためである。

### 4.4 試す 2：グループだけ変える

`main` を `rclpy.spin(node)` に戻し、クライアントを**新しい `MutuallyExclusiveCallbackGroup`** に入れる。

<details>
<summary>ヒント：グループの指定</summary>

`__init__` の中でグループを 1 つ作って `self` に入れ、`create_client` の `callback_group=` に渡す。
渡すのは**作ったもの**である。クラスの名前だけを渡さない（`()` を忘れない）。

</details>

同じように動かして頼む。

**期待される結果:** **まだ固まる。** 同時にやってよい許可は出したが、働く人が 1 人しかいない。

### 4.5 試す 3：両方変える

`main` も `MultiThreadedExecutor` にする。

**期待される結果（ターミナル D）:** 返事が来る。

```
std_srvs.srv.Trigger_Response(success=True, message='distance: 5.01')
```

**期待される結果（ターミナル C）:** `after call` まで進み、`beat` も続く。

```
[INFO] [...] [deadlock_fixed]: before call
[INFO] [...] [deadlock_fixed]: after call
```

### 4.6 まとめ

組み合わせを変えて実際に動かした結果である。`call` を使った場合を示す。

| クライアントのグループ | `SingleThreadedExecutor` | `MultiThreadedExecutor` |
|---|:-:|:-:|
| 指定しない（全部同じグループ） | 固まる | **固まる** |
| クライアントだけ別の `MutuallyExclusiveCallbackGroup` | 固まる | **動く** |
| 全部を 1 つの `ReentrantCallbackGroup` | 固まる | **動く** |

> **Executor は「人手」、コールバックグループは「同時にやってよい許可」。`call` で待つなら、両方が要る。**

**別のグループにするのは「待つ側」と「待たれる側」である。** この例では、待つのはサービスの関数、
待たれるのはクライアントの返事の受け取りになる。この 2 つが別なら、分け方はどちら側を指定してもよい。
タイマだけを別のグループにしても、サービスの関数は固まったままで、**`beat` だけが元気に続く**。
脈があっても、固まっていないとは限らない。

| 種類の選び方 | 向いている場面 |
|---|---|
| 別々の `MutuallyExclusiveCallbackGroup` | **まずこちら。** 同時に動く組み合わせを、必要な分だけに絞れる |
| `ReentrantCallbackGroup` | 同じ関数が、前の回が終わらないうちにもう一度呼ばれてよいとき。`self` の値を同時に書き換えないかを、自分で確かめる必要がある |

---

## Step 5 async と await で直す

### 5.1 待ち方のほうを変える

Step 4 では、待つ人はそのままにして、人を増やした。もう 1 つ、**待っている間、その人をほかの仕事に戻す**方法がある。
Python の `async` / `await` である。

`deadlock_fixed.py` を、次のように変えてみる。**終わったら 4.5 の形に戻す**ので、変える前に写しを取っておく。

| # | 変えるところ |
|:-:|---|
| 1 | サービスの関数を `async def` にする |
| 2 | `call(…)` を `await` と `call_async(…)` の組にする |
| 3 | `main` を、いつもの `rclpy.spin(node)`（**1 人**）に戻す |
| 4 | クライアントの**別のグループは残す** |

`await` は「ここで中断して、返事が来たら続きから再開する」という印で、返事そのものが手に入る。

**期待される結果:** **1 人でも固まらずに**、返事が来る。

### 5.2 グループは、やはり要る

クライアントの `callback_group=` を外して、もう一度動かす。

**期待される結果:** **固まる。** `after call` が出ない。

`await` で中断している間も、サービスの関数は「まだ終わっていない」扱いなので、
同じグループの返事の受け取りは始められない。**`call_async` に変えれば必ず直る、というわけではない。**

| クライアントのグループ | `call` ＋ 1 人 | `call` ＋ 複数人 | `await call_async` ＋ 1 人 | `await call_async` ＋ 複数人 |
|---|:-:|:-:|:-:|:-:|
| 指定しない | 固まる | 固まる | **固まる** | **固まる** |
| 別のグループ | 固まる | 動く | **動く** | **動く** |
| 全部 `Reentrant` | 固まる | 動く | **動く** | **動く** |

### 5.3 使い分け

| 方法 | 向いている場面 |
|---|---|
| `await call_async` ＋ 別のグループ | **コールバックの中から頼むときの第一候補。** 人を増やさないので、2 つの関数が本当に同時に動くことは無い |
| `call` ＋ 複数人 ＋ 別のグループ | `await` を使えない関数の奥で待つとき。ほかにも時間のかかる仕事があって、どうせ複数人にするとき |
| `spin_until_future_complete` | **コールバックの外だけ**（P08 の `spawn_client` の `main`）。サービスの関数の中で使うと、固まる |

### 5.4 相手がいないとき

直したノードでも、**頼む相手が返事をしなければ、いつまでも待つ**。
4.5 の形に戻して動かし、**ターミナル B** の `distance_server` を `Ctrl+C` で止めてから頼むと、返事が来なくなる。

`call` には `timeout_sec=` を付けられる。`2.0` にすると、2 秒待って返事が無ければ **`None`** を返す。
`None` だったときに `success` を `False` にして理由を答えるようにすれば、頼んだ人を待たせ続けずに済む。

> `timeout_sec` は、固まる版に付けても 2 秒で抜けられる。しかし、**相手が答えていても受け取れない**ことに
> 変わりはなく、答えは必ず `None` になる。直したことにはならない。

確かめたら、**ターミナル B** の `distance_server` をもう一度動かし、**ターミナル C** の `deadlock_fixed` も起動し直す。

---

## Step 6 固まらなくても止まっている

デッドロックではなくても、**時間のかかる関数は、ほかの仕事を止める**。

4.5 の形の `deadlock_fixed` で、`call` の直前に `time.sleep(3)` を入れて、頼んでみる（`import time` が要る）。

**期待される結果（ターミナル C）:** 返事は来るが、**`beat` が 3 秒間止まる**。

クライアントは別のグループにしたが、**タイマはサービスの関数と同じグループのまま**だからである。

タイマにも、**もう 1 つ別の** `MutuallyExclusiveCallbackGroup` を指定して、もう一度頼む。

**期待される結果（ターミナル C）:** `before call` の後も、`beat` が 0.5 秒ごとに続く。

```
[INFO] [...] [deadlock_fixed]: before call
[INFO] [...] [deadlock_fixed]: beat 8
[INFO] [...] [deadlock_fixed]: beat 9
...
[INFO] [...] [deadlock_fixed]: after call
```

ロボットで言えば、`beat` は `/cmd_vel` を出し続けるタイマにあたる。計算に 3 秒かかる間、指令が止まるのは危ない。
**止まってはいけない仕事は、別のグループに分ける。**

> `await` にしても、`time.sleep(3)` の間は人がふさがる。`await` で中断できるのは、
> 「返事を待つ」のような、Executor が終わりを知っている待ち時間だけである。

確かめたら、`time.sleep(3)` を消す。

---

## Step 7 P12 に戻る

P12 では、`move_to_server` に `MultiThreadedExecutor` を「決まった書き方」として使った。グループは何も指定していない。
**それなのに、なぜ固まらなかったのか。** Step 4.3 では、同じことをしても固まったはずである。

### 7.1 考える

`move_to_server` の実行の関数は、亀が着くまでループし、`time.sleep` で間を空けている。その間に、次の 2 つも動く必要がある。

- `pose` の受け取り（いまの位置が分からないと、近づいたかどうか判断できない）
- 取り消しの受け付け

`SingleThreadedExecutor` だと、どうなるはずか。Step 3 の言葉で説明してみる。

### 7.2 グループを指定して比べる

`move_to_server` の `ActionServer(...)` に、`callback_group=ReentrantCallbackGroup()` を足して動かす。
P12 と同じように目標を送り、途中で取り消す。

**足す前と何が変わるか、予想してから**動かす。

**期待される結果:** **何も変わらない。** 足しても足さなくても、位置は届き、取り消しも効く。

| `move_to_server` | 実行中に `pose` が届くか | 取り消しが効くか |
|---|:-:|:-:|
| 1 人（P12 の Step 3） | 届かない | 効かない |
| 複数人、グループは指定しない（P12 の形） | **届く** | **効く** |
| 複数人、`ReentrantCallbackGroup` を指定 | 届く | 効く |

**サービスの関数と、アクションの実行の関数は、扱いが違う。** アクションサーバは、目標を受け付けたところで
いったんグループの仕事を終え、実行の関数は**どのグループにも入らない別の仕事**として Executor に渡している。
そのため、**人を増やすだけで足りた**。

公式のサンプルなどが `ReentrantCallbackGroup` を一緒に使っていても、この形のサーバで効いているのは
`MultiThreadedExecutor` のほうである。確かめたら、足した指定を消して P12 の形に戻しておく。

> **「動いたコード」のどこが効いているのかは、1 つずつ足したり外したりすると分かる。**

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、`deadlock_demo` は固まり、`deadlock_fixed` は答えれば、P13 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `deadlock_demo` が固まるのはなぜか。「Executor」と「返事の受け取り」という言葉を使って説明せよ。
2. `MultiThreadedExecutor` に変えただけでは直らなかった。何が足りないか。逆に、グループを分けただけで直らないのはなぜか。
3. `ros2 node list` には出ているノードが、本当に働いているかを確かめるコマンドを 1 つ挙げよ。
4. `call` を `await call_async` に変え、`async def` にもしたのに固まる。どこを見るか。
5. 0.1 秒ごとに `/cmd_vel` を出すタイマと、答えるのに 5 秒かかるサービスを、1 つのノードに入れたい。どう組むか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 両方変えたのに、まだ固まる | `main` に `rclpy.spin(node)` が残っていて、作った Executor を使っていない | `executor.spin()` にする |
| 両方変えたのに、まだ固まる（`beat` は続く） | `distance_server` が動いていない。または、タイマだけを別のグループにした | ターミナル B のログに、答えた記録が増えているかを見る |
| ログが 1 行も出ず、何も答えない | `executor.add_node(node)` を忘れている | 足す |
| `TypeError: CallbackGroup.add_entity() missing 1 required positional argument: 'entity'` | グループのクラスをそのまま渡している | `MutuallyExclusiveCallbackGroup()` と `()` を付ける |
| `SyntaxError: 'await' outside async function` | 関数が `def` のまま | `async def` にする |
| `AttributeError: 'Future' object has no attribute 'success'` | `call_async` の前の `await` が無い | `await` を付ける |
| `TypeError: object Trigger_Response can't be used in 'await' expression` | `call` に `await` を付けている | `call_async` にする |
| `UserWarning: MultiThreadedExecutor is used with a single thread.` | `MultiThreadedExecutor(1)` としている。1 人なので固まる | 数を指定しない（使える CPU の数になる） |
| 直したはずなのに、起動した直後に頼むと固まることがある | 相手が見つかる前に頼んだので、頼みが届いていない（ターミナル B に、答えた記録が出ない） | 条件 6 の `wait_for_service` を入れる |
| `Ctrl+C` を押しても終わらない | 待ち続けている人が残っている | もう 1 回押す |
| 答えの `success` が `False` | `turtle2` がいない | 0 章の `/spawn` を打つ |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。
考え方の要約は [`docs/ros2_essentials.md` の 5 章](../docs/ros2_essentials.md#5-実行モデルexecutor-とコールバック)にある。

---

## 到達確認の答え

1. `rclpy.spin()` の Executor は 1 人で、関数を 1 つずつ呼ぶ。サービスの関数が `call` で返事を待っている間、
   その 1 人が動けない。返事の受け取りも同じ Executor の仕事なので、返事が届いても取り込まれず、`call` が終わらない。
2. 足りないのは**同時にやってよい許可**である。何も指定しないと全部が同じ `MutuallyExclusiveCallbackGroup` に入り、
   サービスの関数が終わるまで返事を受け取れない。グループを分けただけのときは、許可はあるが、**働く人が 1 人しかいない**。
3. `ros2 param get <ノード> use_sim_time`。返ってこなければ、そのノードの `spin` は動いていない。
4. クライアントが、サービスの関数と**同じグループ**に入っていないかを見る。`await` で中断していても、
   関数が終わるまで、同じ `MutuallyExclusiveCallbackGroup` の仕事は始められない。
5. `MultiThreadedExecutor` を使い、タイマとサービスを**別のグループ**に入れる。
   片方だけでは、サービスが答えている 5 秒間、`/cmd_vel` が止まる。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす 2 つのノードをコンテナの一時的なワークスペースで動かし、Executor とグループの組み合わせ（4.6 と 5.2 の表の全項目）・固まったノードの外からの見え方・`timeout_sec`・タイマの止まり方・エラー文を確認済み（rclpy 7.1.12、turtlesim 1.8.4。コードは載せない方針のため省略）。Step 7 の表は、P12 の条件を満たす `move_to_server` でも確認した。`async def` の中の `time.sleep(3)` の間、`beat` が止まることも確認した。PyCharm での操作は未確認 |
