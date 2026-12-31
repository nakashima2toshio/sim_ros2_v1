# P17 ライフサイクルノード ★3

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★3 / 3 時間 |
| 使うもの | `rclpy`、エディタ（PyCharm）。ブラウザと turtlesim は使わない |
| 作るもの | 外からの指示で準備・開始・停止を切り替えられるノード `managed_publisher` |
| 前提 | [P06](P06_pub_sub_timer.md)（パブリッシャとタイマ）と [P09](P09_parameters.md)（パラメータ） |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P17 |
| 対応する公式チュートリアル | Managing nodes with managed lifecycles（C++ のデモ） |

**目的:** 「起動する」ことと「動作を始める」ことを、分けて管理する仕組みを理解する。
P25 で使う Nav2 は、この仕組みを使って、たくさんのノードを順番に動かし始める。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（rclpy 7.1.12、ros2lifecycle 0.32.12）で、
条件を満たすノードを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：ターミナルを揃える](#0-準備ターミナルを揃える)
1. [Step 1 4 つの状態を知る](#step-1-4-つの状態を知る)
2. [Step 2 状態を持つノードを書く](#step-2-状態を持つノードを書く)
3. [Step 3 外から状態を動かす](#step-3-外から状態を動かす)
4. [Step 4 設定を読み直させる](#step-4-設定を読み直させる)
5. [Step 5 わざと準備を失敗させる](#step-5-わざと準備を失敗させる)
6. [Step 6 わざと「active なのに届かない」を起こす](#step-6-わざとactive-なのに届かないを起こす)
7. [Step 7 終わらせる](#step-7-終わらせる)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：ターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | `managed_publisher` を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | 状態を調べる・変える |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 届いているメッセージを見る |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

---

## Step 1 4 つの状態を知る

これまでのノードは、起動した瞬間から配信を始めた。ノードが 1 つならそれでよい。しかし、
「地図のノードの準備ができてから、経路を計算するノードを動かしたい」となると、起動の順番だけでは足りない。
**起動しただけで、まだ準備も配信もしていない**という状態が要る。

**ライフサイクルノード**は、次の 4 つの状態のどれかにいる。

```mermaid
flowchart LR
    S(["起動"]) --> U["unconfigured: 起動しただけ"]
    U -->|"configure"| I["inactive: 準備ができた"]
    I -->|"activate"| A["active: 動作中"]
    A -->|"deactivate"| I
    I -->|"cleanup"| U
    U -->|"shutdown"| F["finalized: 終わり"]
    I -->|"shutdown"| F
    A -->|"shutdown"| F
classDef default fill:#000,stroke:#fff,color:#fff
class S,U,I,A,F default
```

矢印が**遷移**で、外から指示する。遷移の途中で、ノードの決まったメソッドが 1 回呼ばれる。

| 遷移 | 呼ばれるメソッド | そこですること |
|---|---|---|
| `configure` | `on_configure` | 設定を読み、パブリッシャなどを作る |
| `activate` | `on_activate` | 動作を始める |
| `deactivate` | `on_deactivate` | 動作を止める。準備したものは残す |
| `cleanup` | `on_cleanup` | 準備したものを片付ける |
| `shutdown` | `on_shutdown` | 終わる前の片付けをする |

**図に無い矢印は通れない。** `unconfigured` から、いきなり `active` へは行けない。

---

## Step 2 状態を持つノードを書く

### 2.1 条件

`ros2_ws/src/sim_nodes_py/sim_nodes_py/` に **`managed_publisher.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | ノードの名前は `managed_publisher`。`Node` ではなく **`LifecycleNode`** を継承する |
| 2 | 小数のパラメータ `period`（既定値 1.0。配信の間隔、秒）を持つ |
| 3 | `configure` で `period` を読み、`heartbeat`（型 `std_msgs/msg/String`、キューの長さ 10）の**ライフサイクル用の**パブリッシャを作る。`period` が 0 以下なら、`[ERROR]` のログを出して**失敗**にする |
| 4 | `activate` で、`period` 秒ごとのタイマを作る。タイマは `count: 1`、`count: 2` … と 1 ずつ増える文字列を配信し、同じ内容をログにも出す |
| 5 | `deactivate` でタイマを片付ける。`cleanup` と `shutdown` では、タイマ（あれば）とパブリッシャを片付ける |
| 6 | `on_...` が呼ばれるたびに、その名前をログに出す |
| 7 | `Ctrl+C` で、エラーを出さずに終わる（P06 と同じ） |

`std_msgs` への `<depend>` は、P07 で `package.xml` に書いてある。`setup.py` の `entry_points` に
`managed_publisher` を足すのを忘れない。

### 2.2 使う API

`LifecycleNode` と `TransitionCallbackReturn` は、`rclpy.lifecycle` から import する。

| API | 役割 |
|---|---|
| `LifecycleNode` | 状態を持つノード。`Node` でできることは、すべてできる |
| `on_configure(self, state)` など | 遷移のときに呼ばれる。`state` は**遷移する前**の状態（`state.label` が名前） |
| `TransitionCallbackReturn.SUCCESS` / `FAILURE` | 上のメソッドが**必ず返す**値。成功か失敗か |
| `create_lifecycle_publisher(型, トピック名, キューの長さ)` | `active` のときだけ配信するパブリッシャを作る |
| `destroy_lifecycle_publisher(パブリッシャ)` | それを片付ける |
| `destroy_timer(タイマ)` | タイマを片付ける（`Node` のメソッド） |
| `super().on_activate(state)` など | 元のクラスの処理を呼ぶ。**ライフサイクル用のパブリッシャを有効・無効にするのは、ここ**である |

### 2.3 ヒント

<details>
<summary>ヒント 1：<code>__init__</code> には何を書くか</summary>

パラメータの宣言と、「まだ無い」という印（`self.pub = None`、`self.timer = None`）だけでよい。
パブリッシャもタイマも、ここでは作らない。**作る場所を `on_...` に移す**のが、この演習の中心である。

</details>

<details>
<summary>ヒント 2：<code>on_...</code> の最後に何を書くか</summary>

自分の処理を済ませたら、最後の行を `return super().on_activate(state)` の形にする。
元のクラスの処理が、パブリッシャを有効にして `SUCCESS` を返してくれるので、それをそのまま返す。

`on_configure` で `period` が 0 以下だったときは、その前に `return TransitionCallbackReturn.FAILURE` で抜ける。

</details>

<details>
<summary>ヒント 3：片付けをまとめる</summary>

`cleanup` は `inactive` からしか来ないが、`shutdown` は 3 つの状態のどこからでも来る。
タイマやパブリッシャが**無いこともある**ので、`None` でなければ片付けて `None` に戻す、という小さなメソッドを
1 つ作り、`on_cleanup` と `on_shutdown` の両方から呼ぶ。

</details>

### 2.4 ビルドして起動する

**ターミナル A** で実行する。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py managed_publisher
```

**期待される結果（ターミナル A）:** エラーは出ず、**何も配信されない**。
`on_configure` のログも出ない。起動しただけで、まだ何も指示していないからである。

---

## Step 3 外から状態を動かす

### 3.1 いまの状態を見る

**ターミナル B** で、ライフサイクルノードの一覧を見る。

```bash
ros2 lifecycle nodes
```

**期待される結果:** `/managed_publisher`。ふつうのノードを動かしていても、ここには出ない。

```bash
ros2 lifecycle get /managed_publisher
```

**期待される結果:** `unconfigured [1]`。`[ ]` の中は、状態の番号である。

```bash
ros2 lifecycle list /managed_publisher
```

**期待される結果:** いまの状態から**選べる遷移だけ**が出る。`activate` は無い。

```
- configure [1]
	Start: unconfigured
	Goal: configuring
- shutdown [5]
	Start: unconfigured
	Goal: shuttingdown
```

`Goal` が `inactive` ではなく `configuring` なのは、`on_configure` を実行している間の、途中の状態があるためである。

### 3.2 順番を飛ばしてみる

```bash
ros2 lifecycle set /managed_publisher activate
```

**期待される結果:** 断られ、選べる遷移が表示される。状態は `unconfigured` のままである。

```
Unknown transition requested, available ones are:
- configure [1]
- shutdown [5]
```

`Unknown` と出るが、綴りの間違いとは限らない。**いまの状態から選べない遷移**を頼んだときも、同じ文になる。

### 3.3 準備させる

```bash
ros2 lifecycle set /managed_publisher configure
```

**期待される結果（ターミナル B）:** `Transitioning successful`
**期待される結果（ターミナル A）:** `on_configure` のログが 1 行出る。

```bash
ros2 topic info /heartbeat
```

**期待される結果:** `Publisher count: 1`。パブリッシャは、もうできている。

**ターミナル C** で、メッセージを待つ。

```bash
ros2 topic echo /heartbeat
```

**期待される結果:** 何も出ない。`inactive` は「準備はできたが、動いていない」状態だからである。
**ターミナル C はこのままにしておく。**

### 3.4 動かして、止める

**ターミナル B** で動作を始める。

```bash
ros2 lifecycle set /managed_publisher activate
```

**期待される結果（ターミナル C）:** 1 秒ごとに届き始める。

```
data: 'count: 1'
---
data: 'count: 2'
---
```

止める。

```bash
ros2 lifecycle set /managed_publisher deactivate
```

**期待される結果（ターミナル C）:** 届かなくなる。ノードは終わっておらず、`ros2 lifecycle get` は `inactive [2]` を返す。

もう一度 `activate` すると、数は**続きから**増える。`deactivate` では、準備したものも数も残っているためである。

> 💡 状態が変わるたびに、ノードは `/managed_publisher/transition_event` に知らせを出す。
> 状態を変える指示のほうは、`/managed_publisher/change_state` というサービスである（`ros2 service list` に出る）。
> つまりライフサイクルは、これまで学んだトピックとサービスの上に作られている。

---

## Step 4 設定を読み直させる

**ターミナル B** で、`active` のまま間隔を縮めてみる。

```bash
ros2 param set /managed_publisher period 0.2
```

**期待される結果:** `Set parameter successful` と出るが、**ターミナル C** の速さは 1 秒ごとのままである。
P09 の Step 4 と同じで、値を読む場所（`on_configure`）を、まだ通っていない。

`deactivate` してから `activate` しても、やはり変わらない。**準備からやり直す**必要がある。

```bash
ros2 lifecycle set /managed_publisher deactivate
```

```bash
ros2 lifecycle set /managed_publisher cleanup
```

**期待される結果:** `cleanup` の後は、`ros2 topic list` から `/heartbeat` が消える
（**ターミナル C** の `echo` を動かしたままだと、受け取る側がいるので残る）。

```bash
ros2 lifecycle set /managed_publisher configure
```

```bash
ros2 lifecycle set /managed_publisher activate
```

**期待される結果（ターミナル C）:** 0.2 秒ごとに届く。`ros2 topic hz /heartbeat` で見ると、約 5 Hz になる。

**ノードを終わらせずに、設定を読み直して動かし直せた。**

---

## Step 5 わざと準備を失敗させる

### 5.1 FAILURE を返す

**ターミナル A** を `Ctrl+C` で止め、間違った設定で起動する。

```bash
ros2 run sim_nodes_py managed_publisher --ros-args -p period:=0.0
```

**期待される結果:** 起動はできる。設定を確かめるのは `configure` のときだからである。

**ターミナル B** で準備させる。

```bash
ros2 lifecycle set /managed_publisher configure
```

**期待される結果（ターミナル B）:** `Transitioning failed`
**期待される結果（ターミナル A）:** 自分で書いた `[ERROR]` のログが出る。

```bash
ros2 lifecycle get /managed_publisher
```

**期待される結果:** `unconfigured [1]`。失敗すると**元の状態に戻る**。

だから、設定を直してもう一度頼めばよい。

```bash
ros2 param set /managed_publisher period 1.0
```

```bash
ros2 lifecycle set /managed_publisher configure
```

**期待される結果:** `Transitioning successful`。

### 5.2 例外は、理由が表示されない

失敗には、もう 1 つの起き方がある。`on_activate` の**先頭**に、わざと例外を起こす行を足す。

```python
raise RuntimeError('boom')
```

**ターミナル A** で起動し直し、**ターミナル B** で `configure` → `activate` の順に指示する。

**期待される結果**

- **ターミナル B:** `activate` が `Transitioning failed` になる
- **ターミナル A:** **何も出ない。** `boom` も `Traceback` も表示されず、ノードも落ちない
- `ros2 lifecycle get` は、`inactive` ではなく **`unconfigured [1]`** になる

rclpy が、`on_...` の中の例外を受け止めて「エラー」に変えているためである
（rclpy 7.1.12 のソースにも、ここでログを出す処理は TODO と書かれている）。

| 起きたこと | 行き先 |
|---|---|
| `FAILURE` を返した | 元の状態に戻る |
| 例外が起きた、または `ERROR` を返した | `on_error` が呼ばれる。それが `SUCCESS` を返せば `unconfigured`、そうでなければ `finalized` |

`on_error` を書いていないときは、元のクラスの処理が `SUCCESS` を返すので、`unconfigured` になる。

> **`Transitioning failed` なのにログが無ければ、例外を疑う。** 名前の打ち間違い（`AttributeError`）でも、同じ見え方になる。
> `on_...` の中を `try` / `except` で囲み、`get_logger().error(...)` で例外を表示させると、理由が分かる。

この「エラー」の道では、`on_cleanup` は呼ばれない。`on_configure` で作ったパブリッシャが残るので、
そのまま `configure` し直すと `ros2 topic info /heartbeat` の `Publisher count` が 2 になる。
本格的なノードでは、`on_error` にも片付けを書く。

確かめたら、足した行を消す。

---

## Step 6 わざと「active なのに届かない」を起こす

ライフサイクルノードで、いちばん見つけにくい間違いを体験する。
`on_activate` の最後の行を、次のように**差し替える**（`super()` を呼ばない）。

```python
return TransitionCallbackReturn.SUCCESS
```

**ターミナル A** で起動し直し、**ターミナル B** で `configure` → `activate` の順に指示する。

**期待される結果**

| 見る場所 | 表示 |
|---|---|
| `ros2 lifecycle set … activate` | `Transitioning successful` |
| `ros2 lifecycle get` | `active [3]` |
| **ターミナル A** のログ | `count: 1`、`count: 2` … と増えていく |
| `ros2 topic info /heartbeat` | `Publisher count: 1` |
| `ros2 topic echo /heartbeat` | **何も届かない** |

`get` もログも正常に見えるのに、届かない。警告も出ない。

ライフサイクル用のパブリッシャは、自分の中に「有効かどうか」の印を持っている。無効の間に `publish` を呼ぶと、
**エラーも警告も出さずに、何もしないで戻る**。その印を有効にするのが `super().on_activate(state)` である。

この性質は、普段は役に立つ。タイマを `on_configure` で作り、`inactive` の間も動かしていても、
外には何も出ていかない。ただし**タイマの中の処理は動き続ける**（数は増えていく）ので、
止めたいなら、2.1 の条件のように `on_deactivate` でタイマも片付ける。

> 💡 ふつうの `create_publisher` で作ると、この仕組みは働かない。`inactive` でも配信されてしまう。

確かめたら、`return super().on_activate(state)` に戻す。

---

## Step 7 終わらせる

**ターミナル A** で起動し直し、`configure` → `activate` まで進めてから、**ターミナル B** で終わらせる。

```bash
ros2 lifecycle set /managed_publisher shutdown
```

**期待される結果:** `Transitioning successful`。`active` から直接行ける。

```bash
ros2 lifecycle get /managed_publisher
```

**期待される結果:** `finalized [4]`。`ros2 lifecycle list` を打っても、選べる遷移は 1 つも出ない。

ただし、**プログラムはまだ動いている**。`ros2 node list` に出るし、ターミナル A も戻ってこない。
`shutdown` は状態の話で、プログラムを終わらせるのは `Ctrl+C` である。

**ターミナル A** と **C** を `Ctrl+C` で止める。

### Nav2 との関係

P25 で使う Nav2 の主なノードは、どれもライフサイクルノードである。手で 1 つずつ `set` する代わりに、
`lifecycle_manager` というノードが、決められた順番で `configure` と `activate` を頼んでいく。
だから「Nav2 が起動しているのに動かない」ときは、`ros2 lifecycle get` を打ち、
**どのノードが `active` になっていないか**を見るのが、最初の一手になる。

---

## 到達確認

次の 5 問に答えられ、`ros2 lifecycle set` で配信の有無を切り替えられれば、P17 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `unconfigured` のノードを配信させるには、どの遷移をどの順に頼むか。飛ばすとどうなるか。
2. `deactivate` と `cleanup` は、何が違うか。
3. `ros2 param set` で間隔を変えたのに、`deactivate` → `activate` しても変わらなかった。なぜか。
4. `ros2 lifecycle get` は `active` なのに、メッセージが届かない。コードのどこを疑うか。
5. `activate` が `Transitioning failed` になった。状態が `inactive` のときと `unconfigured` のときで、何が起きたと考えられるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 起動しても何も配信されない | `active` になっていない | 正常である。`configure` → `activate` の順に頼む |
| `Unknown transition requested, available ones are:` | いまの状態から選べない遷移か、綴りの間違い | その下に出る一覧から選ぶ |
| `Node not found` | ノードが動いていないか、名前が違う。起動した直後にも出ることがある | `ros2 lifecycle nodes` で確かめる。直後なら数秒待つ |
| `Transitioning failed` で、ログに何も無い | `on_...` の中で例外が起きた | 5.2。`try` / `except` でログに出す |
| `active` なのに届かず、警告も無い | `super().on_activate(state)` を呼んでいない | Step 6 |
| `inactive` なのに配信される | ふつうの `create_publisher` で作っている | `create_lifecycle_publisher` にする |
| `set` が返ってこず、ノードが `'NoneType' object has no attribute 'to_label'` で落ちる | `on_...` が何も返していない | `return` を書く |
| `deactivate` → `activate` のたびに配信が速くなる | 古いタイマを片付けずに、新しいタイマを作っている | `on_deactivate` で `destroy_timer` を呼ぶ |
| 状態が `finalized` のまま動かない | `shutdown` した。または `on_error` が `SUCCESS` を返さなかった | `finalized` からは戻れない。ノードを起動し直す |
| `Transition is not registered` でノードが落ちる | `ros2 service call` で、選べない遷移を直接頼んだ | 先に確かめてくれる `ros2 lifecycle set` を使う |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `configure` → `activate`。いきなり `activate` を頼むと `Unknown transition requested` と断られ、状態は変わらない。
2. `deactivate` は動作を止めるだけで、準備したもの（パブリッシャなど）は残り、`inactive` になる。
   `cleanup` は準備したものも片付けて、`unconfigured` に戻す。
3. `period` を読むのは `on_configure` だからである。`cleanup` → `configure` → `activate` で、準備からやり直す。
4. `on_activate` が `super().on_activate(state)` を呼んでいるかを見る。呼ばないと、ライフサイクル用のパブリッシャは
   無効のままで、`publish` は黙って何もしない。
5. `inactive` に戻っていれば、`on_activate` が `FAILURE` を返した（自分で「失敗」と判断した）。
   `unconfigured` まで戻っていれば、例外が起きたか、`ERROR` を返した。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たすノードと、わざと間違えた 10 通りのノードをコンテナの一時的なワークスペースで動かし、`ros2 lifecycle` の出力・配信の有無・エラー文を確認済み（rclpy 7.1.12、ros2lifecycle 0.32.12、lifecycle_msgs 2.0.4。コードは載せない方針のため省略）。例外が受け止められる理由は、コンテナに入っている rclpy のソースでも確認した。PyCharm での操作と、Nav2 の `lifecycle_manager` の動作は未確認 |
