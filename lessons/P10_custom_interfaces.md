# P10 カスタムインターフェース ★3

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | `ros2 pkg create`、`colcon build`、turtlesim、エディタ（PyCharm） |
| 作るもの | 自分の型を 3 つ持つ `sim_interfaces` パッケージと、その型で配信する `pose_logger`（P06 のノードに書き足す） |
| 前提 | [P06](P06_pub_sub_timer.md) の `pose_logger` が動くこと |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P10 |
| 対応する公式チュートリアル | Creating custom msg and srv files ／ Implementing custom interfaces |

**目的:** 自分のメッセージ型・サービス型・アクション型を定義して、ノードから使えるようになる。
P08 では、距離を文字列にして `message` に入れた。合う型が無かったからである。今度は、**合う型を自分で作る**。

**コードは自分で書く。** 本書に載せるのは、条件・書き方の決まり・段階的なヒントまでで、完成したファイルは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（rosidl_default_generators 1.6.1、turtlesim 1.8.4）で、
条件を満たすパッケージを作って確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 入れ物を作る](#step-1-入れ物を作る)
2. [Step 2 メッセージ型を 1 つ作る](#step-2-メッセージ型を-1-つ作る)
3. [Step 3 サービス型とアクション型を足す](#step-3-サービス型とアクション型を足す)
4. [Step 4 自分の型で配信する](#step-4-自分の型で配信する)
5. [Step 5 わざと型を食い違わせる](#step-5-わざと型を食い違わせる)
6. [Step 6 わざとビルドを失敗させる](#step-6-わざとビルドを失敗させる)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る（Step 4 から） |
| **エディタ** | Mac で PyCharm | 型とコードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim を動かす（Step 4 から） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | `pose_logger` を動かす（Step 4 から） |
| **ターミナル C** | Mac で `./scripts/sh.sh` | パッケージの作成・ビルド・確認 |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、断りがなければ `/workspace/ros2_ws` で打つ。

---

## Step 1 入れ物を作る

### 1.1 なぜ別のパッケージにするか

型は、`sim_nodes_py` の中ではなく、**型だけのパッケージ**に入れる。理由は 2 つある。

- 送る側と受け取る側の**両方が使う**ものなので、どちらか一方のノードに持たせない
- `sim_nodes_py` のような **`ament_python` のパッケージでは、型を作れない**

型のファイルは、ビルドのときに Python や C++ のコードへ変換される。その変換のしくみが、
CMake を使う `ament_cmake` のパッケージにしか無い。**C++ は書かないが、このパッケージだけは `ament_cmake` にする。**

```mermaid
flowchart LR
    F["自分で書く<br/>TurtleStatus.msg"] -->|"colcon build"| G["自動で作られる<br/>Python のクラス"]
    G -->|"import"| P["送る側のノード"]
    G -->|"import"| S["受け取る側のノード"]
classDef default fill:#000,stroke:#fff,color:#fff
class F,G,P,S default
```

### 1.2 作る

**ターミナル C** で実行する。`Your Name` と `you@example.com` は、P05 と同じものに置き換える。

```bash
cd /workspace/ros2_ws/src
```

```bash
ros2 pkg create sim_interfaces --build-type ament_cmake --license Apache-2.0 --maintainer-name "Your Name" --maintainer-email you@example.com
```

**期待される結果（主要な行）:**

```
package name: sim_interfaces
...
build type: ament_cmake
...
creating ./sim_interfaces/package.xml
...
creating ./sim_interfaces/CMakeLists.txt
```

`include/` と `src/` もできるが、C++ のコードを置く場所なので、この演習では使わない。消してもよい。

P05 と比べると、`setup.py` が無く、代わりに **`CMakeLists.txt`** がある。
「何を、どうビルドするか」を書くファイルである。

`package.xml` の `TODO: Package description` は、P05 と同じように、このパッケージの説明に書き換える。

---

## Step 2 メッセージ型を 1 つ作る

3 つを一度に作らず、**1 つ作ってビルドが通ることを確かめてから**、残りを足す。

### 2.1 型のファイルを書く

`sim_interfaces/` の中に **`msg/`** フォルダを作り、**`TurtleStatus.msg`** を置く。

| # | 条件 |
|:-:|---|
| 1 | ファイル名は `TurtleStatus.msg`（**大文字で始め、`_` を使わない**） |
| 2 | 下の表のフィールドを、上から順に持つ |
| 3 | 1 行目に、この型が何を表すかをコメントで書く |

| フィールド | 型 | 意味 |
|---|---|---|
| `name` | 文字列 | 亀の名前 |
| `x` | 小数（64 ビット） | 横の位置 |
| `y` | 小数（64 ビット） | 縦の位置 |
| `near_wall` | 真偽 | 壁に近いか |

**書き方の決まり**は、P02 や P08 で `ros2 interface show` が見せた形そのものである。

- 1 行に 1 つ、`型 名前` の順に書く
- フィールド名は小文字と数字と `_` で書き、小文字で始める
- `#` から後ろはコメントになる

型の名前は、よく使うものだけ挙げる。

| 書き方 | 意味 | Python での値 |
|---|---|---|
| `string` | 文字列 | `str` |
| `bool` | 真偽 | `bool` |
| `int32` / `int64` | 整数 | `int` |
| `float32` / `float64` | 小数 | `float` |

<details>
<summary>ヒント：お手本を見る</summary>

P02 で調べた `turtlesim/msg/Pose` と、P08 で調べた `std_srvs/srv/Trigger` が、そのままお手本になる。

```bash
ros2 interface show turtlesim/msg/Pose
```

型と名前の間は、空白 1 つで足りる。

</details>

### 2.2 CMakeLists.txt に書き足す

ファイルを置いただけでは、型として扱われない。`CMakeLists.txt` に、次の 2 つを書き足す。

| 書くもの | 役割 |
|---|---|
| `find_package(rosidl_default_generators REQUIRED)` | 型を変換する道具を使えるようにする |
| `rosidl_generate_interfaces(${PROJECT_NAME} …)` | `…` に並べたファイルを変換する |

`…` には、`"msg/TurtleStatus.msg"` のように、**パッケージのフォルダから見た場所**を引用符で囲んで書く。
複数あるときは、空白か改行で区切る（`,` は付けない）。

**順番に決まりがある。** 上から、`find_package` → `rosidl_generate_interfaces` → `ament_package()` の順にする。
`ament_package()` は、はじめから最後の行にある。

### 2.3 package.xml に書き足す

`<buildtool_depend>ament_cmake</buildtool_depend>` の下に、次の 3 つを足す。

| タグ | 中身 | 意味 |
|---|---|---|
| `<buildtool_depend>` | `rosidl_default_generators` | ビルドのときに要る |
| `<exec_depend>` | `rosidl_default_runtime` | 使うときに要る |
| `<member_of_group>` | `rosidl_interface_packages` | 「型のパッケージ」の仲間であるという印 |

`<member_of_group>` は、`<export>` より前に置く。

### 2.4 ビルドして確かめる

**ターミナル C** で、**`ros2_ws` に戻ってから**ビルドする。

```bash
cd /workspace/ros2_ws
```

```bash
colcon build --symlink-install --packages-select sim_interfaces
```

**期待される結果（時間は環境で変わる）:** Python だけのパッケージより、少し長くかかる。型を変換しているためである。

```
Starting >>> sim_interfaces
Finished <<< sim_interfaces [4.44s]

Summary: 1 package finished [4.50s]
```

新しいパッケージなので、読み込み直してから、型を表示する。

```bash
source install/setup.bash
```

```bash
ros2 interface show sim_interfaces/msg/TurtleStatus
```

**期待される結果（1 行目は自分で書いたコメント）:**

```
# The state of one turtle
string name
float64 x
float64 y
bool near_wall
```

**自分の型が、標準の型とまったく同じように扱える。** Python のクラスができていることも確かめる。

```bash
python3 -c "from sim_interfaces.msg import TurtleStatus; print(TurtleStatus())"
```

**期待される結果:**

```
sim_interfaces.msg.TurtleStatus(name='', x=0.0, y=0.0, near_wall=False)
```

値を入れていないフィールドは、空文字・0.0・`False` になっている。

---

## Step 3 サービス型とアクション型を足す

### 3.1 条件

`sim_interfaces/` の中に `srv/` と `action/` を作り、次の 2 つを置く。

**`srv/SetTarget.srv`** — 目標の位置を渡す

| 部分 | フィールド | 型 | 意味 |
|---|---|---|---|
| リクエスト | `x`、`y` | 小数（64 ビット） | 目標の位置 |
| レスポンス | `accepted` | 真偽 | 受け入れたか |
| | `message` | 文字列 | 理由の説明 |

**`action/MoveTo.action`** — 目標の位置まで動かす（**P12 でそのまま使う**）

| 部分 | フィールド | 型 | 意味 |
|---|---|---|---|
| Goal | `x`、`y` | 小数（64 ビット） | 目標の位置 |
| Result | `success` | 真偽 | 着いたか |
| | `final_distance` | 小数（64 ビット） | 終わったときの、目標までの距離 |
| Feedback | `remaining_distance` | 小数（64 ビット） | 目標までの残りの距離 |

部分と部分の間は、**`---` だけの行**で区切る。`.srv` には 1 つ、`.action` には 2 つ要る。

どちらも `CMakeLists.txt` の `rosidl_generate_interfaces` に書き足す。`package.xml` は変えなくてよい。

### 3.2 ビルドして確かめる

```bash
colcon build --symlink-install --packages-select sim_interfaces
```

```bash
ros2 interface package sim_interfaces
```

**期待される結果（順番は変わることがある）:** 3 つ並ぶ。

```
sim_interfaces/srv/SetTarget
sim_interfaces/msg/TurtleStatus
sim_interfaces/action/MoveTo
```

**足りないものがあれば、`CMakeLists.txt` への書き忘れである。** 書き忘れても、ビルドは**成功する**。
だから、ビルドの後にこのコマンドで数を確かめる。

```bash
ros2 interface show sim_interfaces/action/MoveTo
```

**期待される結果:**

```
float64 x
float64 y
---
bool success
float64 final_distance
---
float64 remaining_distance
```

Python からは、部分ごとに別のクラスとして見える。

```bash
python3 -c "from sim_interfaces.srv import SetTarget; print(SetTarget.Request()); print(SetTarget.Response())"
```

**期待される結果:**

```
sim_interfaces.srv.SetTarget_Request(x=0.0, y=0.0)
sim_interfaces.srv.SetTarget_Response(accepted=False, message='')
```

P08 で `Spawn.Request()` と書いたのは、これだった。アクションでは `MoveTo.Goal()`・`MoveTo.Result()`・
`MoveTo.Feedback()` の 3 つになる。

`SetTarget` と `MoveTo` は、この演習では定義するところまでにする。

---

## Step 4 自分の型で配信する

### 4.1 条件

P06 の **`pose_logger.py`** に、次の働きを書き足す。

| # | 条件 |
|:-:|---|
| 1 | **`/turtle1/status`** に、**`sim_interfaces/msg/TurtleStatus`** を送る |
| 2 | 位置が届くたびに送る。`name` は `turtle1`、`x` と `y` は届いた位置にする |
| 3 | `near_wall` は、P06 で WARN にした条件（`x` か `y` が 1.0 より小さい、または 10.0 より大きい）と同じにする |
| 4 | P06 のログと、`Ctrl+C` での終わり方は変えない |

`sim_nodes_py` の `package.xml` に、`sim_interfaces` の `<depend>` を書き足す。
**自分のパッケージに頼るときも、書き方は同じ**である。

<details>
<summary>ヒント 1：import の形</summary>

P06 の `from geometry_msgs.msg import Twist` と同じ形である。`/` を `.` に変え、型の名前を最後に書く。

</details>

<details>
<summary>ヒント 2：どこで送るか</summary>

タイマは要らない。位置が届いたときに呼ばれるメソッドの中で、続けて送ればよい。

ログには `throttle_duration_sec` が付いているので 1 秒に 1 回になるが、送るほうには効かない。
**届くたびに送る**ことになる。

</details>

<details>
<summary>ヒント 3：near_wall</summary>

P06 では、条件に合うかどうかを `if` で分けた。その条件の結果（`True` か `False`）を変数に入れておくと、
ログの分岐と `near_wall` の両方に使える。

</details>

### 4.2 ビルドする

`package.xml` を変えたので、**ターミナル C** でビルドする。今度は `--packages-up-to` を使う。

```bash
colcon build --symlink-install --packages-up-to sim_nodes_py
```

**期待される結果:** `sim_interfaces` が**先に**、`sim_nodes_py` が後にビルドされる。

```
Starting >>> sim_interfaces
Finished <<< sim_interfaces [...]
Starting >>> sim_nodes_py
Finished <<< sim_nodes_py [...]

Summary: 2 packages finished [...]
```

`--packages-up-to` は、指定したパッケージと、**それが頼っているもの全部**をビルドする。
頼っていることは `package.xml` から読むので、`<depend>` を書き忘れると、`sim_nodes_py` しかビルドされない。

### 4.3 動かす

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B** で `pose_logger` を動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py pose_logger
```

> ⚠️ **前から開いていたターミナルでは、`source` をやり直す。** P05 で一度 `source` していても、
> その時点で `sim_interfaces` は無かった。やり直さないと `No module named 'sim_interfaces'` で落ちる。

**ターミナル C** で中身を見る。

```bash
ros2 topic echo --once /turtle1/status
```

**期待される結果:**

```
name: turtle1
x: 5.544444561004639
y: 5.544444561004639
near_wall: false
---
```

亀を壁の近くへ移して、もう一度見る。

```bash
ros2 service call /turtle1/teleport_absolute turtlesim/srv/TeleportAbsolute "{x: 0.5, y: 5.5, theta: 0.0}"
```

```bash
ros2 topic echo --once /turtle1/status
```

**期待される結果:** `x: 0.5`・`y: 5.5` になり、`near_wall: true` に変わる。

受け取る側は、文字列を読み解かなくても、`near_wall` をそのまま条件に使える。**P08 で不便だった点が、これで解消する。**

---

## Step 5 わざと型を食い違わせる

**この演習で一番大事な失敗を、自分で起こしておく。**

### 5.1 動かしたまま、型を変える

**ターミナル B** の `pose_logger` は、**止めずにそのままにする。**

`TurtleStatus.msg` の最後に、亀の向きを表すフィールドを 1 行足す。名前は `theta`、型は小数（64 ビット）にする。

**ターミナル C** で、型だけをビルドする。

```bash
colcon build --symlink-install --packages-select sim_interfaces
```

`ros2 interface show sim_interfaces/msg/TurtleStatus` で、`float64 theta` が増えたことを確かめる。

### 5.2 予想して、見る

`pose_logger` は動き続けている。**ターミナル C で `echo` すると、何が見えるか**を予想してから打つ。

```bash
ros2 topic echo /turtle1/status
```

**期待される結果:** **何も出ない。** エラーも警告も出ず、`pose_logger` のほうにも何も出ない。

止めずに、もう 1 つ**ターミナル D** を開いて（Mac で `./scripts/sh.sh`）、調べる。

```bash
ros2 topic info -v /turtle1/status
```

**期待される結果（主要な行。値は書いたファイルで変わる）:**

```
Publisher count: 1

Node name: pose_logger
...
Topic type: sim_interfaces/msg/TurtleStatus
Topic type hash: RIHS01_68a02bd7...
...
Subscription count: 1

Node name: _ros2cli_...
...
Topic type: sim_interfaces/msg/TurtleStatus
Topic type hash: RIHS01_81bb199e...
```

`Topic type` は同じなのに、**`Topic type hash` が違う**。これは型の**中身**から計算した値で、
フィールドが 1 つでも変わると別の値になる。

**なぜか。** `pose_logger` は、起動したときに読み込んだ**古い型**で送り続けている。
`echo` は、いま起動したので**新しい型**を待っている。名前は同じでも中身が違うので、繋がらない。

> **P07 の QoS と違い、警告も出ない。** 「型もトピック名も合っているのに届かない」ときは、`Topic type hash` を見る。

`echo` を `Ctrl+C` で止める。

### 5.3 直す

**ターミナル B** の `pose_logger` を `Ctrl+C` で止めて、起動し直す。**ビルドはしない。**

```bash
ros2 run sim_nodes_py pose_logger
```

もう一度、**ターミナル C** で見る。

```bash
ros2 topic echo --once /turtle1/status
```

**期待される結果:** 届くようになり、`theta: 0.0` が増えている。

`0.0` なのは、`pose_logger` がまだ `theta` に値を入れていないからである。**入れ忘れは、エラーにならない。**
届いた `Pose` の `theta` を入れるように書き足し、亀を回して値が変わることを確かめる。

```bash
ros2 service call /turtle1/teleport_relative turtlesim/srv/TeleportRelative "{linear: 0.0, angular: 1.0}"
```

> **型を変えたら、その型を使っているノードを、送る側も受け取る側も、すべて起動し直す。**

Python のノードは、起動するときに型を読み込むので、起動し直すだけでよい。
C++ のノードは型を組み込んでビルドするので、ビルドし直すことも要る
（[トラブルシューティング 5.2](../docs/troubleshooting.md#52-インターフェース変更が反映されない)）。

---

## Step 6 わざとビルドを失敗させる

型のビルドは、エラーの表示が長い。**どこを読めばよいか**を、先に練習しておく。

次を 1 つずつ試し、**ターミナル C** でビルドする。確かめたら、毎回元に戻す。

```bash
colcon build --symlink-install --packages-select sim_interfaces
```

| # | 壊し方 | 探す言葉 |
|:-:|---|---|
| 1 | `near_wall` を `nearWall` にする | `'nearWall' is an invalid field name` |
| 2 | `float64 x` を `float x` にする | `Error processing 'float x' of 'sim_interfaces/TurtleStatus'` |
| 3 | `SetTarget.srv` の `---` を消す | `Could not find separator '---' between request and response` |
| 4 | `MoveTo.action` の `---` を 1 つ消す | `Number of '---' separators nonconformant with action definition` |
| 5 | `package.xml` の `<member_of_group>` を消す | `Packages installing interfaces must include` |

**読み方のこつ**

- `Traceback` や `^^^^^` の並びは、変換する道具の中身である。読み飛ばしてよい
- 1 と 2 は `Error processing` の行、3 と 4 は `rosidl_adapter.parser.` で始まる行、5 は `CMake Error` のすぐ下に理由がある
- 長い文は途中で改行される。上の言葉も、行をまたいで表示されることがある

2 の理由の文は、`'float' is an invalid message name` となる。「小数の型の名前が違う」とは言ってくれない。
知らない名前なので、**自作の型の名前**だと思われている。

すべて戻したら、ビルドが通ることと、`ros2 interface package sim_interfaces` に 3 つ並ぶことを確かめる。
終わったら、**ターミナル A と B** を `Ctrl+C` で止める。

### 余力があれば：ほかの型を部品にする

フィールドの型には、`geometry_msgs/Point position` のように、ほかのパッケージの型も書ける。
その場合は、次の 3 つも要る。

- `CMakeLists.txt` に `find_package(geometry_msgs REQUIRED)`
- `rosidl_generate_interfaces` の、ファイルの並びの後に `DEPENDENCIES geometry_msgs`
- `package.xml` に `geometry_msgs` の `<depend>`

2 つ目を忘れると、`KeyError: 'geometry_msgs'` でビルドが失敗する。

---

## 到達確認

次の 5 問に答えられ、`ros2 interface show sim_interfaces/msg/TurtleStatus` で自分の型が表示され、
`pose_logger` からその型で配信できれば、P10 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. Python しか書かないのに、`sim_interfaces` を `ament_cmake` で作ったのはなぜか。
2. `.msg` ファイルを新しく足してビルドが成功したのに、`ros2 interface show` で見つからない。何を忘れたか。
3. `ament_python` のノードが `sim_interfaces` を使うとき、`package.xml` に `<depend>` を書くと何が変わるか。
4. `.msg` にフィールドを足してビルドした後、`echo` に何も出なくなった。どうすれば直るか。どこを見れば原因が分かるか。
5. `.srv` と `.action` では、`---` の数が違う。それぞれの部分は何か。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Unknown package 'sim_interfaces'` | `source` していないか、ビルドに失敗している | ビルドの結果に `Failed` が無いか見て、`source install/setup.bash` |
| ビルドは成功したのに、型が見つからない | `rosidl_generate_interfaces` に書いていない | ファイルの場所を書き足す |
| `Unknown CMake command "rosidl_generate_interfaces"` | `find_package(rosidl_default_generators REQUIRED)` が無いか、後ろにある | `rosidl_generate_interfaces` より前に書く |
| `rosidl_generate_interfaces() must be called before ament_package()` | `ament_package()` より後ろに書いている | `ament_package()` を最後の行にする |
| `the passed file 'msg/…' doesn't exist` | 書いた場所と、実際のファイル名が違う | 大文字・小文字も含めて揃える |
| `'turtle_status' is an invalid message name` | 型のファイル名が小文字で始まっているか、`_` が入っている | `TurtleStatus.msg` の形にする |
| `ModuleNotFoundError: No module named 'sim_interfaces'` | そのターミナルで `source` し直していない | `source install/setup.bash` |
| `'TurtleStatus' object has no attribute '…'` | フィールド名の綴りが違うか、型を足した後にビルドしていない | `ros2 interface show` の名前と見比べる |
| ``Assertion `PyBool_Check(field)' failed.`` で落ちる | `near_wall` に真偽でない値を入れている | `True` か `False` を入れる。値を入れた行ではなく、**送るとき**に落ちる |
| `echo` に何も出ない | 型を変えた後、ノードを起動し直していない | Step 5 |
| PyCharm で `sim_interfaces` に赤い線が出る | PyCharm が、できたクラスの場所を知らない | 実行には影響しない。クラスは `install/sim_interfaces/lib/python3.12/site-packages/` にある |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. 型のファイルを Python などのコードに変換するしくみが、CMake を使う `ament_cmake` のパッケージにしか無いため。
   `ament_python` のパッケージに `.msg` を置いてもビルドは成功するが、型は作られない。
2. `CMakeLists.txt` の `rosidl_generate_interfaces` への書き足し。書かれていないファイルは無視され、エラーにもならない。
3. `sim_interfaces` に頼っていることが colcon に伝わる。`--packages-up-to sim_nodes_py` で一緒にビルドされ、
   順番も `sim_interfaces` が先になる。
4. その型を使っているノードを、すべて起動し直す。`ros2 topic info -v` の `Topic type hash` が、
   送る側と受け取る側で違っていれば、これが原因である。
5. `.srv` は 1 つで、リクエストとレスポンスを分ける。`.action` は 2 つで、Goal・Result・Feedback を**この順に**分ける。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。コンテナの一時的なワークスペースで、パッケージの作成からビルド・型の表示・`pose_logger` からの配信・型の食い違い・ビルドの失敗例までを行い、コマンドの出力とエラー文を確認済み（rosidl_default_generators 1.6.1、turtlesim 1.8.4、rclpy 7.1.12。書いたファイルは載せない方針のため省略）。型を変えた後に `echo` へ何も出ないことは 3 回試して 3 回とも同じだった。C++ のノードでビルドし直しが要ることは確かめていない。亀を回すと `/turtle1/pose` の `theta` が変わることは確認したが、`theta` を書き足した `pose_logger` は動かしていない。ブラウザの見え方と、PyCharm での操作は未確認 |
