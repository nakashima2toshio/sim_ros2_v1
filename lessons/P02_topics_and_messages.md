# P02 トピックとメッセージ型の操作 ★1

| 項目 | 内容 |
|---|---|
| ステージ | S1 観察する（CLI のみ・コードは書かない） |
| 難易度 / 目安 | ★1 / 2 時間 |
| 使うもの | turtlesim、`ros2 topic`、`ros2 interface`、ブラウザ（noVNC） |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P02 |
| 対応する公式チュートリアル | Understanding topics |

**目的:** トピックに流れるデータの中身と型を、自分で調べて、自分で送れるようになる。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4）で実行して確かめたものである。
ブラウザの見え方など、実機で確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 トピックの一覧を見る](#step-1-トピックの一覧を見る)
2. [Step 2 トピックの繋がりを調べる](#step-2-トピックの繋がりを調べる)
3. [Step 3 メッセージ型を調べる](#step-3-メッセージ型を調べる)
4. [Step 4 流れているデータを読む](#step-4-流れているデータを読む)
5. [Step 5 流れる速さを測る](#step-5-流れる速さを測る)
6. [Step 6 自分でメッセージを送る](#step-6-自分でメッセージを送る)
7. [Step 7 亀に円を描かせる](#step-7-亀に円を描かせる)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

[P01](P01_observe_nodes.md#0-準備画面とターミナルを揃える) と同じ構成を使う。

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim 本体を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | キー操作（teleop）を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 観察・送信のコマンドを打つ |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B** で teleop を起動する。

```bash
ros2 run turtlesim turtle_teleop_key
```

ターミナル A と B は、Step 5 の終わりまでこのまま動かしておく。

---

## Step 1 トピックの一覧を見る

**ターミナル C** で実行する。

```bash
ros2 topic list
```

**期待される結果:**

```
/parameter_events
/rosout
/turtle1/cmd_vel
/turtle1/color_sensor
/turtle1/pose
```

`-t` を付けると、型も表示される。

```bash
ros2 topic list -t
```

**期待される結果:**

```
/parameter_events [rcl_interfaces/msg/ParameterEvent]
/rosout [rcl_interfaces/msg/Log]
/turtle1/cmd_vel [geometry_msgs/msg/Twist]
/turtle1/color_sensor [turtlesim/msg/Color]
/turtle1/pose [turtlesim/msg/Pose]
```

**トピックは名前の付いたデータの通り道**で、通り道ごとに流せる**型**が 1 つに決まっている。

> 💡 起動した直後は、`/turtle1/` のトピックが出ないことがある。
> ノード同士がお互いを見つけるまで少し時間がかかるためで、数秒おいてもう一度実行する。

---

## Step 2 トピックの繋がりを調べる

```bash
ros2 topic info /turtle1/cmd_vel
```

**期待される結果:**

```
Type: geometry_msgs/msg/Twist
Publisher count: 1
Subscription count: 1
```

送り手（teleop）が 1 つ、受け手（turtlesim）が 1 つある。`--verbose` でノード名まで分かる。

```bash
ros2 topic info /turtle1/cmd_vel --verbose
```

**期待される結果（主要な行）:**

```
Publisher count: 1

Node name: teleop_turtle
...
Endpoint type: PUBLISHER
...
QoS profile:
  Reliability: RELIABLE
...
  Durability: VOLATILE

Subscription count: 1

Node name: turtlesim
...
Endpoint type: SUBSCRIPTION
```

`QoS profile` は**配送の条件**である。送り手と受け手の条件が合わないと、名前と型が合っていても
データは届かない。詳しくは P07 で学ぶ。

---

## Step 3 メッセージ型を調べる

`/turtle1/cmd_vel` の型 `geometry_msgs/msg/Twist` の中身を調べる。

```bash
ros2 interface show geometry_msgs/msg/Twist
```

**期待される結果:**

```
# This expresses velocity in free space broken into its linear and angular parts.

Vector3  linear
	float64 x
	float64 y
	float64 z
Vector3  angular
	float64 x
	float64 y
	float64 z
```

| フィールド | 意味 | turtlesim での動き |
|---|---|---|
| `linear.x` | 前後の速度 | 正で前進、負で後退 |
| `angular.z` | 旋回の速度（ラジアン毎秒） | 正で左回り、負で右回り |

同じように `turtlesim/msg/Pose` を調べる。

```bash
ros2 interface show turtlesim/msg/Pose
```

**期待される結果:**

```
float32 x
float32 y
float32 theta

float32 linear_velocity
float32 angular_velocity
```

型の名前は `パッケージ名/msg/型名` の形である。

---

## Step 4 流れているデータを読む

### 4.1 速度の指令を読む

**ターミナル C** で実行する。実行した直後は何も表示されない。

```bash
ros2 topic echo /turtle1/cmd_vel
```

**ターミナル B をクリックして**、上矢印キーを 1 回押す。

**期待される結果（ターミナル C）:**

```
linear:
  x: 2.0
  y: 0.0
  z: 0.0
angular:
  x: 0.0
  y: 0.0
  z: 0.0
---
```

キーを押したときだけ 1 件ずつ表示される。teleop は**キーが押されたときだけ送る**ためである。
続けて左右の矢印も押し、どのフィールドが変わるかを見る。

**期待される結果（ターミナル C）:** 左矢印では `angular` の `z` が `2.0`、右矢印では `-2.0` になる。

確認できたら **`Ctrl+C` で止める**（Step 6 で自分が送るときに影響するため、開いたままにしない）。

### 4.2 亀の位置を読む

```bash
ros2 topic echo /turtle1/pose --once
```

`--once` は 1 件だけ表示して終了する指定である。

**期待される結果（亀を動かしていない場合）:**

```
x: 5.544444561004639
y: 5.544444561004639
theta: 0.0
linear_velocity: 0.0
angular_velocity: 0.0
---
```

4.1 で矢印キーを押しているので、値はこれと違う。亀を矢印キーで動かしてからもう一度実行し、
`x`・`y`・`theta` が変わることを確かめる。`theta` は向き（ラジアン）で、0 は右向きである。

---

## Step 5 流れる速さを測る

```bash
ros2 topic hz /turtle1/pose
```

**期待される結果（数秒おきに更新される。数値は多少ばらつく）:**

```
average rate: 62.397
	min: 0.011s max: 0.021s std dev: 0.00192s window: 127
```

`/turtle1/pose` は、亀が止まっていても**1 秒間に約 62 回**送られ続けている。
4.1 の `cmd_vel` と違い、**状態を知らせるトピックは一定の周期で流す**のが普通である。
`Ctrl+C` で止める。

---

## Step 6 自分でメッセージを送る

teleop の代わりに、自分が送り手になる。**ターミナル B の teleop を `Ctrl+C` で止める。**

**ターミナル C** で実行する。

```bash
ros2 topic pub --once /turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}}"
```

**期待される結果（ターミナル C）:**

```
publisher: beginning loop
publishing #1: geometry_msgs.msg.Twist(linear=geometry_msgs.msg.Vector3(x=2.0, y=0.0, z=0.0), angular=geometry_msgs.msg.Vector3(x=0.0, y=0.0, z=0.0))
```

先頭に `Waiting for at least 1 matching subscription(s)...` が出ることがある。
受け手が見つかるまで待っているという意味である。

**期待される結果（ブラウザ）:** 亀が少し前に進んで止まる。

> ⚠️ `/turtle1/cmd_vel` の `echo` を別のターミナルで開いたままにすると、**亀が動かないことがある**。
> `--once` は受け手が 1 つ見つかった時点で送るので、`echo` が先に見つかると、
> turtlesim が見つかる前に送り終えてしまうためである。
> `echo` で見ながら送りたいときは、受け手を 2 つ待つ `-w 2` を付ける（`--once -w 2`）。

| 引数 | 意味 |
|---|---|
| `--once` | 1 回だけ送る |
| `/turtle1/cmd_vel` | 送り先のトピック |
| `geometry_msgs/msg/Twist` | 型 |
| `"{linear: {x: 2.0}}"` | 中身（YAML 形式）。書かなかったフィールドは 0 になる |

YAML の書き方の注意:

- 全体を `"` で囲む
- `:` の**後ろに空白を入れる**
- フィールド名は小文字のまま書く

空白を忘れて `"{linear:{x:1.0}}"` と書くと、次のエラーになる。

```
Failed to populate field: 'Vector3' object has no attribute 'x:1.0'
```

下書きには、全フィールドが入ったひな形を出す `ros2 interface proto` が使える。

```bash
ros2 interface proto geometry_msgs/msg/Twist
```

---

## Step 7 亀に円を描かせる

**先に自分で考える。** Step 3 で調べた 2 つのフィールドと、送り続ける指定 `-r`（1 秒あたりの回数）を使うと、
亀に円を描かせられる。どんなコマンドになるか。

<details>
<summary>ヒント 1</summary>

前進しながら旋回し続けると、円になる。

</details>

<details>
<summary>ヒント 2</summary>

`linear.x` と `angular.z` の両方に 0 でない値を入れ、`--once` の代わりに `-r 1` を付ける。

</details>

<details>
<summary>コマンドの例</summary>

```bash
ros2 topic pub -r 1 /turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}, angular: {z: 1.8}}"
```

</details>

**期待される結果（ターミナル C）:** `publishing #1:`、`publishing #2:` … と 1 秒ごとに増える。

**期待される結果（ブラウザ）:** 亀が白い線で円を描き続ける。

`Ctrl+C` で止める。**期待される結果:** 亀は約 1 秒以内に止まる。
turtlesim は、指令が 1 秒より長く途切れると速度を 0 にする。
`--once` で少ししか進まなかったのはこのためである。

値を変えて試す。円の半径はおよそ `linear.x ÷ angular.z` になる。

| 試すこと | 予想してから実行する |
|---|---|
| `angular.z` を `-1.8` にする | 回る向きはどうなるか |
| `linear.x` を `4.0` にする | 円の大きさはどうなるか |

壁にぶつかると、**ターミナル A** に次の警告が出る。

```
[WARN] [...] [turtlesim]: Oh no! I hit the wall! (Clamping from [x=3.274794, y=11.128187])
```

後片付けとして、ターミナル A の turtlesim も `Ctrl+C` で止める。

---

## 到達確認

次の 4 問に答えられたら P02 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. `geometry_msgs/msg/Twist` にはどんなフィールドがあるか。turtlesim を動かすのに使うのはどれか。
2. `ros2 topic pub` だけで亀に円運動をさせるコマンドを、何も見ずに書けるか。
3. `/turtle1/cmd_vel` と `/turtle1/pose` で、データの流れ方はどう違うか。
4. 知らないトピックに出会ったとき、型と中身の形を調べる手順を説明せよ。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `ros2 topic list` に `/turtle1/...` が出ない | turtlesim が起動していない、または起動直後 | ターミナル A を確かめ、数秒おいて再実行する |
| `Waiting for at least 1 matching subscription(s)...` が出続ける | 受け手がいない | turtlesim が動いているか、トピック名の綴りが正しいかを確かめる |
| `Failed to populate field: ...` | YAML の書き方かフィールド名の誤り | Step 6 の注意を確かめる。`ros2 interface show` で綴りを見る |
| `pub` のコマンドが引数の誤りで実行されない | `{...}` を `"` で囲んでいない | 全体を `"` で囲む |
| `echo` に何も出ない | そのトピックに送り手がいないか、まだ何も送られていない | `ros2 topic info <トピック>` で Publisher の数を確かめる |
| `pub --once` で送ったのに亀が動かない | 同じトピックの `echo` が開いていて、turtlesim が見つかる前に送り終えた | `echo` を止めるか、`-w 2` を付ける |
| 亀が少ししか動かない | `--once` は 1 回しか送らない | 動かし続けるには `-r 1` を使う |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `linear` と `angular` の 2 つで、それぞれに `x`・`y`・`z` がある。
   turtlesim の前後と旋回には `linear.x` と `angular.z` を使う。
2. `ros2 topic pub -r 1 /turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}, angular: {z: 1.8}}"`
   （数値は 0 でなければよい）。
3. `cmd_vel` は指令を出すときだけ流れる（teleop はキーを押したとき）。
   `pose` は状態が変わらなくても一定の周期（約 62 Hz）で流れ続ける。
4. `ros2 topic list -t` か `ros2 topic type` で型を調べ、`ros2 interface show <型>` でフィールドを見る。
   実際の値は `ros2 topic echo` で確かめる。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。コマンドの出力は実機（turtlesim 1.8.4）で確認済み。画面なし描画で実行したため、ブラウザの見え方は未確認。teleop の左右キー、`-r 1` を `Ctrl+C` で止めたときの見え方も未確認。約 1 秒で止まる仕様は Jazzy 版のソース（`turtlesim/src/turtle.cpp`）で確認 |
| 2026-12-31 | `echo` を開いたまま `pub --once` を使うと亀に届かないことがある点と、`-w 2` による対処を追加（実機で確認。届かなかったのは 5 回中 2 回、`-w 2` では 3 回中 0 回。`--once` が受け手を 1 つだけ待つことは、ros2cli の Jazzy 版のソース `ros2topic/verb/pub.py` で確認）。teleop の左右キーの値、円の描画、送信を止めた後に亀が止まることも実機で確認。noVNC のブラウザ経由の見え方は未確認 |
