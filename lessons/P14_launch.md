# P14 launch ファイル ★3

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | turtlesim、S2 で作ったノード、`launch` / `launch_ros`、エディタ（PyCharm）、ブラウザ（noVNC） |
| 作るもの | `sim_bringup` パッケージと、亀の数と速さを引数で変えられる `turtles.launch.py` |
| 前提 | [P08](P08_service_client.md) の `spawn_client`・`distance_server`、[P11](P11_namespace_remap.md) まで進めた `circle_driver`・`pose_logger`（送り先が相対名） |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P14 |
| 対応する公式チュートリアル | Intermediate — Launch |

**目的:** 複数のノードの起動・設定・名前空間を、**1 つのファイルで管理できる**ようになる。
P11 の最後では、ターミナルを何枚も開いて長いコマンドを打った。今度は、それを 1 行にする。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成した launch ファイルは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4、rclpy 7.1.12）で、
条件を満たす launch ファイルを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 sim_bringup パッケージを作る](#step-1-sim_bringup-パッケージを作る)
2. [Step 2 速さを引数にする](#step-2-速さを引数にする)
3. [Step 3 1 匹分を別のファイルに分ける](#step-3-1-匹分を別のファイルに分ける)
4. [Step 4 亀の数を引数にする](#step-4-亀の数を引数にする)
5. [Step 5 YAML を渡し、どちらが勝つかを確かめる](#step-5-yaml-を渡しどちらが勝つかを確かめる)
6. [Step 6 何を変えたらビルドが要るか](#step-6-何を変えたらビルドが要るか)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る |
| **エディタ** | Mac で PyCharm | launch ファイルを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | launch を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | ビルドと、確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、断りが無ければ `/workspace/ros2_ws` で打つ。
**turtlesim は launch が起動するので、先に動かしておかない。** 前の演習のノードが残っていたら、止めておく。

---

## Step 1 sim_bringup パッケージを作る

### 1.1 なぜ別のパッケージにするか

launch ファイルは、いくつものパッケージのノードを組み合わせる。
ノードの置き場所（`sim_nodes_py`）とは分けて、**「起動のしかた」だけを持つパッケージ**を作るのが普通である。
名前には、よく `_bringup` を付ける。

**ターミナル B** で作る。

```bash
cd /workspace/ros2_ws/src
```

```bash
ros2 pkg create sim_bringup --build-type ament_python --license Apache-2.0 --dependencies launch launch_ros sim_nodes_py turtlesim
```

```bash
cd /workspace/ros2_ws
```

`--dependencies` に書いたものは、`package.xml` に `<depend>` として入る。

### 1.2 最初の launch ファイル

`src/sim_bringup/` の下に `launch` というフォルダを作り、その中に **`turtles.launch.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | `generate_launch_description` という名前の関数を置き、`LaunchDescription` を **`return` で返す** |
| 2 | turtlesim のノードを 1 つだけ起動する |

| API | 役割 |
|---|---|
| `from launch import LaunchDescription` | 起動するものの並びを入れる箱。リストを渡す |
| `from launch_ros.actions import Node` | ノードを 1 つ起動する |
| `Node(package=…, executable=…)` | `ros2 run` の後ろに書く 2 つと同じもの |

<details>
<summary>ヒント：お手本を読む</summary>

P04 で読んだ `multisim.launch.py` が、そのまま手本になる。
`import launch_ros.actions` のように書き方が少し違うが、中身は同じである。

```bash
cat /opt/ros/jazzy/share/turtlesim/launch/multisim.launch.py
```

</details>

> 💡 `Node` という名前だが、P05 からの `rclpy.node.Node` とは**別物**である。
> launch の `Node` は「このノードを起動せよ」という**指示書**で、これ自体はノードではない。

### 1.3 わざと見つからなくする

`setup.py` には何も足さず、**ターミナル B** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_bringup
```

**ターミナル A** で動かす。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_bringup turtles.launch.py
```

**期待される結果:** ビルドは成功したのに、見つからない。

```
file 'turtles.launch.py' was not found in the share directory of package 'sim_bringup' which is at '/workspace/ros2_ws/install/sim_bringup/share/sim_bringup'
```

`ros2 launch` が探すのは `src/` ではなく、**`install/` の `share/` の中**である。
そこへ置くものは、`setup.py` に書いて知らせる必要がある。**ビルドは、書き忘れを教えてくれない。**

### 1.4 登録する

`src/sim_bringup/setup.py` の `data_files` を直す。

| # | 条件 |
|:-:|---|
| 1 | `launch/` の中の `*.launch.py` を、`share/sim_bringup/launch` に置く |
| 2 | `config/` の中の `*.yaml` を、`share/sim_bringup/config` に置く（Step 5 で使う） |

<details>
<summary>ヒント 1：data_files の形</summary>

中身は「**置き先のフォルダ**」と「**置くファイルのリスト**」の組である。
はじめから入っている `package.xml` の行を手本にして、同じ形の行を 2 つ足す。

</details>

<details>
<summary>ヒント 2：ファイルのリストを作る</summary>

1 つずつ書いてもよいが、増やすたびに直すことになる。
`from glob import glob` を足すと、`glob('launch/*.launch.py')` で、当てはまるファイルのリストが作れる。
当てはまるファイルが無ければ空のリストになるので、`config/` がまだ空でも困らない。

</details>

**ターミナル B** でビルドし、**ターミナル A** で動かす。

```bash
colcon build --symlink-install --packages-select sim_bringup
```

```bash
ros2 launch sim_bringup turtles.launch.py
```

**期待される結果（ブラウザ）:** turtlesim のウィンドウが開く。

確かめたら、**ターミナル A** を `Ctrl+C` で止める。launch が、起動したものを全部止めてくれる。

---

## Step 2 速さを引数にする

### 2.1 条件

`turtles.launch.py` に、`turtle1` を動かすノードを足す。

| # | 条件 |
|:-:|---|
| 1 | 名前空間 `turtle1` で、`circle_driver` と `pose_logger` を起動する |
| 2 | **`speed`** という引数を受け取る。既定値は `1.0`。説明の文も付ける |
| 3 | `speed` の値を、`circle_driver` のパラメータ `linear_speed` に渡す |
| 4 | `speed:=2` のように**整数で書かれても動く** |

### 2.2 使う API

| API | 役割 |
|---|---|
| `Node(…, namespace='名前')` | P11 の `-r __ns:=` と同じ |
| `Node(…, parameters=[{'名前': 値}])` | P09 の `-p` と同じ。**リストの中に辞書**を入れる |
| `DeclareLaunchArgument('名前', default_value='文字列', description='説明')` | 引数を受け付けると宣言する（`launch.actions`） |
| `LaunchConfiguration('名前')` | 引数の値が**起動のときに入る場所**（`launch.substitutions`） |
| `ParameterValue(値, value_type=float)` | 型を決めて渡す（`launch_ros.parameter_descriptions`） |

launch ファイルは、上から順に「実行」されるのではない。まず**指示書の並びを作り**、その後で launch がそれを実行する。
並びを作っている時点では、引数の値はまだ決まっていない。だから、値の代わりに「あとで値が入る場所」
（`LaunchConfiguration`）を書いておく。`print` しても、`2.0` のような値は出てこない。

<details>
<summary>ヒント 1：部品の置き場所</summary>

`DeclareLaunchArgument` も `Node` も、`LaunchDescription` に渡すリストの要素である。
宣言は、使うノードより**前**に置く。

</details>

<details>
<summary>ヒント 2：値の渡し方</summary>

`parameters=[{'linear_speed': ○○}]` の ○○ に、`LaunchConfiguration` を `ParameterValue` で包んだものを入れる。
`'speed'` とだけ書くと、`speed` という**文字列**が渡ってしまう。

</details>

### 2.3 確かめる

`--symlink-install` でビルドしてあるので、ビルドは要らない（理由は Step 6 で確かめる）。

まず、受け付ける引数を見る（**ターミナル A**）。

```bash
ros2 launch sim_bringup turtles.launch.py --show-args
```

**期待される結果（説明は自分で書いたもの）:**

```
Arguments (pass arguments as '<name>:=<value>'):

    'speed':
        前に進む速さ
        (default: '1.0')
```

ノードは起動しない。**他人の作った launch ファイルを使うときも、まずこれを打つ。**

```bash
ros2 launch sim_bringup turtles.launch.py
```

**期待される結果**

- **ブラウザ:** `turtle1` が円を描く
- **ターミナル A:** `pose_logger` のログが、`[pose_logger-3]` のような印を付けて流れる

`Ctrl+C` で止め、速さを変えて動かす。

```bash
ros2 launch sim_bringup turtles.launch.py speed:=2.0
```

**期待される結果（ブラウザ）:** さっきより大きな円を、速く描く。

`speed:=2` でも同じように動くことを確かめたら、`Ctrl+C` で止める。

### 2.4 わざと型を間違える

`ParameterValue` で包むのをやめ、`LaunchConfiguration` をそのまま渡してみる。

**`speed:=2.0` と `speed:=2` で、それぞれどうなるか**を予想してから、両方を試す。

**期待される結果**

- `speed:=2.0` は、動く
- `speed:=2` では `circle_driver` だけが落ち、**ほかのノードは動き続ける**

```
[circle_driver-2] rclpy.exceptions.InvalidParameterTypeException: Trying to set parameter 'linear_speed' to '2' of type 'INTEGER', expecting type 'DOUBLE': linear_speed
[ERROR] [circle_driver-2]: process has died [pid ..., exit code 1, cmd '...'].
```

P09 と同じ、整数と小数の食い違いである。**launch は、1 つ落ちても残りを止めない。** ログが多いと見落とすので、
思ったとおりに動かないときは **`process has died`** を探す。

確かめたら、`ParameterValue` に戻す。

---

## Step 3 1 匹分を別のファイルに分ける

### 3.1 考え方

2 匹目を足すとき、同じ `Node` をもう 2 つ書き写すこともできる。しかし、3 匹目・4 匹目と増えると、直す場所も増えていく。
**1 匹分をまとめたファイルを作り、名前空間を変えて 2 回読み込む**。

```mermaid
flowchart TB
    T["turtles.launch.py"] --> S["turtlesim"]
    subgraph G1["GroupAction：名前空間 turtle1"]
        I1["one_turtle.launch.py"]
        I1 --> C1["circle_driver"]
        I1 --> P1["pose_logger"]
    end
    subgraph G2["GroupAction：名前空間 turtle2"]
        I2["one_turtle.launch.py"]
        I2 --> C2["circle_driver"]
        I2 --> P2["pose_logger"]
    end
    T --> I1
    T --> I2
classDef default fill:#000,stroke:#fff,color:#fff
class T,S,I1,C1,P1,I2,C2,P2 default
style G1 fill:#1a1a1a,stroke:#fff,color:#fff
style G2 fill:#1a1a1a,stroke:#fff,color:#fff
```

### 3.2 条件

| # | 条件 |
|:-:|---|
| 1 | `launch/one_turtle.launch.py` を作り、`circle_driver` と `pose_logger` を移す。引数 `speed` も宣言する |
| 2 | `one_turtle.launch.py` には、**亀の名前も名前空間も書かない** |
| 3 | `turtles.launch.py` は、`one_turtle.launch.py` を名前空間 `turtle1` と `turtle2` で 1 回ずつ読み込む |
| 4 | `turtles.launch.py` が受け取った `speed` を、読み込む側へ渡す |

### 3.3 使う API

| API | 役割 |
|---|---|
| `IncludeLaunchDescription(場所, launch_arguments=…)` | 別の launch ファイルを読み込む（`launch.actions`） |
| `launch_arguments={'名前': 値}.items()` | 渡す引数。**最後に `.items()` を付ける** |
| `FindPackageShare('パッケージ名')` | そのパッケージの `share/` の場所（`launch_ros.substitutions`） |
| `PathJoinSubstitution([場所, 'フォルダ', 'ファイル'])` | 場所をつなげる（`launch.substitutions`） |
| `PushRosNamespace('名前')` | **これより後**のノードに、名前空間を付ける（`launch_ros.actions`） |
| `GroupAction([…])` | 中で起きた変化を、外へ漏らさないようにくくる（`launch.actions`） |

<details>
<summary>ヒント 1：1 匹分の形</summary>

`GroupAction` のリストに、2 つのものを**この順で**入れる。

1. `PushRosNamespace`（名前空間を付ける）
2. `IncludeLaunchDescription`（1 匹分を読み込む）

</details>

<details>
<summary>ヒント 2：同じことを 2 回書かない</summary>

launch ファイルは普通の Python である。亀の名前を受け取って `GroupAction` を返す関数を
`generate_launch_description` の外に作り、`turtle1` と `turtle2` で呼ぶとよい。

</details>

### 3.4 確かめる

**ファイルを新しく足した**ので、ビルドが要る（**ターミナル B**）。

```bash
colcon build --symlink-install --packages-select sim_bringup
```

**ターミナル A** で動かす。

```bash
ros2 launch sim_bringup turtles.launch.py
```

**ターミナル B** で確かめる。

```bash
ros2 node list
```

**期待される結果:** 2 匹分のノードが、別々の名前空間にある。

```
/turtle1/circle_driver
/turtle1/pose_logger
/turtle2/circle_driver
/turtle2/pose_logger
/turtlesim
```

ブラウザで動いているのは `turtle1` だけである。`turtle2` 用のノードはいるが、**亀がまだいない**。Step 4 で出す。

確かめたら、**ターミナル A** を `Ctrl+C` で止める。

### 3.5 わざとくくらない

`GroupAction` を外し、`PushRosNamespace` と `IncludeLaunchDescription` を、`LaunchDescription` のリストに直接並べる
（`turtle1` の 2 つ、`turtle2` の 2 つの順）。

**2 匹目のノードの名前はどうなるか**を予想してから、同じように起動して `ros2 node list` を打つ。

**期待される結果:** 2 匹目が、`turtle1` の**中**に入ってしまう。

```
/turtle1/circle_driver
/turtle1/pose_logger
/turtle1/turtle2/circle_driver
/turtle1/turtle2/pose_logger
/turtlesim
```

`PushRosNamespace` は、いまの名前空間に**重ねて足す**。`GroupAction` で囲むと、
囲みの終わりで元に戻る。エラーは出ないので、**名前空間を使った launch では `ros2 node list` を必ず見る**。

確かめたら、`GroupAction` に戻す。

---

## Step 4 亀の数を引数にする

### 4.1 どのノードを起動するか

S2 で作ったノードのうち、この launch に入れるものを決める。

| ノード | 入れるか | 理由 |
|---|---|---|
| `circle_driver`（P06・P09） | 1 匹に 1 つ | 亀を動かす本体 |
| `pose_logger`（P06・P10） | 1 匹に 1 つ | 状態を `status` に流す |
| `spawn_client`（P08） | 2 匹のとき 1 つ | 2 匹目の亀を出す |
| `distance_server`（P08） | 2 匹のとき 1 つ | 2 匹の距離なので、1 匹では答えられない |
| P05 の空のノード、P07 の QoS の実験 | 入れない | 学ぶための使い捨てで、構成の一部ではない |

**「作ったもの全部」ではなく、「一緒に動いて意味があるもの」を入れる。**

### 4.2 条件

| # | 条件 |
|:-:|---|
| 1 | **`num_turtles`** という引数を受け取る。既定値は `2`。**`1` と `2` 以外は断る** |
| 2 | `2` のときだけ、`spawn_client`・`distance_server`・`turtle2` の 1 匹分を起動する |
| 3 | `spawn_client` と `distance_server` には、名前空間を付けない |

| API | 役割 |
|---|---|
| `DeclareLaunchArgument(…, choices=['1', '2'])` | 決めた値だけを受け付ける |
| `IfCondition(…)` | 真のときだけ起動する条件（`launch.conditions`） |
| `EqualsSubstitution(場所, '値')` | 2 つが同じかどうか（`launch.substitutions`） |
| `Node(…, condition=…)` / `GroupAction(…, condition=…)` | 条件を付ける |

<details>
<summary>ヒント 1：Python の if では書けない</summary>

`if LaunchConfiguration('num_turtles') == '2':` は、思ったとおりに動かない。
並びを作っている時点では、値がまだ入っていないからである（Step 2.2）。
**起動するかどうかの判断も、指示書に書いて launch に任せる。** それが `condition` である。

</details>

<details>
<summary>ヒント 2：条件の組み立て</summary>

「`num_turtles` の場所」と「`'2'`」を `EqualsSubstitution` に渡し、それを `IfCondition` に渡す。
引数の値はいつも文字列なので、`2` ではなく `'2'` と比べる。

</details>

### 4.3 確かめる

コードの変更だけなので、ビルドは要らない。**ターミナル A** で動かす。

```bash
ros2 launch sim_bringup turtles.launch.py
```

**期待される結果（ターミナル A、主要な行）:** `spawn_client` は、仕事を終えると自分で終わる。

```
[spawn_client-4] [INFO] [...] [spawn_client]: spawned: turtle2
[spawn_client-4] [INFO] [...] [spawn_client]: spawned: turtle3
[spawn_client-4] [INFO] [...] [spawn_client]: spawned: turtle4
[INFO] [spawn_client-4]: process has finished cleanly [pid ...]
```

**期待される結果（ブラウザ）:** `turtle1` と `turtle2` が円を描く。
P08 の `spawn_client` は 3 匹を出すので、`turtle3` と `turtle4` は止まったままそこにいる。

**ターミナル B** で、`distance_server` も動いていることを確かめる。

```bash
ros2 service call /turtle_distance std_srvs/srv/Trigger
```

**期待される結果（最後の行。距離は動いているので毎回変わる）:**

```
std_srvs.srv.Trigger_Response(success=True, message='5.22')
```

> 💡 **順番を気にしなくてよいのはなぜか。** launch は全部をほぼ同時に起動し、turtlesim の準備を待ってはくれない。
> うまくいくのは、P08 で `spawn_client` に「相手が見つかるまで待つ」を書いたからである。
> **起動の順番は launch に頼らず、ノードの側で待つ。**

`Ctrl+C` で止め、1 匹だけにする。

```bash
ros2 launch sim_bringup turtles.launch.py speed:=2.0 num_turtles:=1
```

**期待される結果（`ros2 node list`）:** 2 匹目に関わるものが、どれも無い。

```
/turtle1/circle_driver
/turtle1/pose_logger
/turtlesim
```

`Ctrl+C` で止め、断られることも確かめる。

```bash
ros2 launch sim_bringup turtles.launch.py num_turtles:=3
```

**期待される結果（主要な行）:** 何も起動せずに終わる。

```
[ERROR] [launch.actions.declare_launch_argument]: Argument "num_turtles" provided value "3" is not valid. Valid options are: ['1', '2']
```

### 4.4 引数の名前を打ち間違えると

```bash
ros2 launch sim_bringup turtles.launch.py sped:=2.0
```

**期待される結果:** **エラーも警告も出ず**、速さは既定値の 1.0 のままである。

宣言していない名前を渡しても、launch は何も言わない。**引数が効かないときは、`--show-args` の名前と見比べる。**

---

## Step 5 YAML を渡し、どちらが勝つかを確かめる

### 5.1 困っていること

速さを 2.0 にして、2 匹を動かす。

```bash
ros2 launch sim_bringup turtles.launch.py speed:=2.0
```

**期待される結果:** `turtle2` が左の壁に当たり、**ターミナル A** に WARN が出る。

```
[turtlesim_node-1] [WARN] [...] [turtlesim]: Oh no! I hit the wall! (Clamping from [x=-0.003403, y=6.864624])
```

`turtle2` は壁の近くにいるので、曲がる速さを 2 倍にして、円を小さくしたい。
**亀ごとに違う値**は、引数よりも YAML に書くのが向いている。

### 5.2 条件

| # | 条件 |
|:-:|---|
| 1 | `src/sim_bringup/config/turtles.yaml` を作り、`angular_speed` を `turtle1` は `1.0`、`turtle2` は `2.0` にする |
| 2 | `one_turtle.launch.py` の `circle_driver` に、この YAML と `speed` の**両方**を渡す。YAML を先に書く |

書き方は、P11 の `two_turtles.yaml` と同じである。YAML の場所は、Step 3 と同じ部品で組み立てる。

<details>
<summary>ヒント：両方を渡す</summary>

`parameters` はリストなので、並べて書ける。1 つ目に YAML の場所、2 つ目に Step 2 の辞書を入れる。

</details>

新しいファイルを足したので、ビルドしてから（**ターミナル B**）、もう一度動かす（**ターミナル A**）。

```bash
colcon build --symlink-install --packages-select sim_bringup
```

```bash
ros2 launch sim_bringup turtles.launch.py speed:=2.0
```

**期待される結果:** `turtle2` は小さな円を描き、壁に当たらない。`Oh no! I hit the wall!` も出ない。

### 5.3 同じ名前が両方にあると

**実験のために**、`turtles.yaml` の `turtle1` に `linear_speed: 3.0` を足す。`speed` を付けずに起動する。

```bash
ros2 launch sim_bringup turtles.launch.py
```

**YAML の 3.0 と、引数の既定値の 1.0 の、どちらになるか**を予想してから、**ターミナル B** で確かめる。

```bash
ros2 param get /turtle1/circle_driver linear_speed
```

次に、`parameters` のリストの中で、YAML と辞書の順番を入れ替えて、もう一度確かめる。

**期待される結果**

| `parameters` の順番 | 値 |
|---|---|
| `[YAML, {引数}]` | `1.0`（引数） |
| `[{引数}, YAML]` | `3.0`（YAML） |

> **後ろに書いたものが勝つ。**

1 行目には、見落としやすいことが 1 つある。**`speed` を付けていないのに、YAML が負けている。**
引数を渡さなくても、既定値の 1.0 が渡されるからである。この順番で書く限り、YAML の `linear_speed` が使われることは無い。

**1 つの値は、引数か YAML のどちらか一方で決める。** この演習では、次のように分けた。

| 決め方 | 向いているもの | この演習では |
|---|---|---|
| 引数 | 起動のたびに変えたいもの | `speed`・`num_turtles` |
| YAML | いつも同じでよいもの、亀ごとに違うもの | `angular_speed` |

確かめたら、足した行を消し、順番を `[YAML, {引数}]` に戻す。

---

## Step 6 何を変えたらビルドが要るか

ここまでで、ビルドが要るときと要らないときがあった。**ターミナル B** で理由を見る。

```bash
ls -l install/sim_bringup/share/sim_bringup/launch
```

**期待される結果（主要な部分）:** 本物ではなく、`->` で別の場所を指している。

```
one_turtle.launch.py -> /workspace/ros2_ws/build/sim_bringup/launch/one_turtle.launch.py
turtles.launch.py -> /workspace/ros2_ws/build/sim_bringup/launch/turtles.launch.py
```

たどっていくと `src/` のファイルに着く。だから、`src/` を直せばすぐに効く。
一方、**どのファイルを指すかはビルドのときに決まる**ので、増やしたファイルはビルドするまで現れない。

| 変えたもの | `--symlink-install` あり | なし |
|---|---|---|
| launch・YAML の**中身** | 要らない | **要る** |
| launch・YAML を**新しく足した** | **要る** | **要る** |
| `setup.py` | **要る** | **要る** |

`--symlink-install` を付けずにビルドすると、`->` ではなく**コピー**が置かれる。
「直したのに変わらない」ときは、この `ls -l` で確かめる。

> 💡 本書の手順と `./scripts/build.sh` は、いつも `--symlink-install` を付けている。

終わったら、**ターミナル A** を `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、`speed:=2.0` の引数で動きが変わり、`--show-args` で引数の一覧が出れば、P14 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. ビルドは成功したのに、`ros2 launch` が「見つからない」と言う。何を疑うか。2 つ挙げよ。
2. `turtles.launch.py` の中で `print(LaunchConfiguration('speed'))` としても、`2.0` とは表示されない。なぜか。
3. `PushRosNamespace` を 2 回、`GroupAction` 無しで並べると、2 回目のノードの名前はどうなるか。
4. YAML に `linear_speed: 3.0` と書いたのに、`speed` を付けずに起動しても 3.0 にならない。なぜか。
5. launch の中で turtlesim より先に `spawn_client` が動き始めても、うまくいく。なぜか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `file '…' was not found in the share directory of package` | `data_files` に登録していないか、足した後にビルドしていない | Step 1.4。登録してビルドする |
| `Package 'sim_bringup' not found` | `source` していないか、ビルドしていない | `source install/setup.bash` |
| `SyntaxError: invalid syntax. Perhaps you forgot a comma?` | リストの要素の間に `,` が無い | エラーに出た行番号の近くを見る |
| `'NoneType' object has no attribute 'get_launch_arguments_…'` | `generate_launch_description` が何も返していない | `return` を付ける |
| `launch configuration 'speed' does not exist` | 引数を宣言していない | `DeclareLaunchArgument` を、使う場所より前に置く |
| `executable '…' not found on the libexec directory` | 実行名の綴りが違うか、`sim_nodes_py` に登録していない | `ros2 pkg executables sim_nodes_py` で確かめる |
| `malformed launch argument 'speed=2.0'` | `:=` の `:` が無い | `speed:=2.0` にする |
| 引数を渡しても変わらない | 引数の名前が違う（エラーは出ない） | `--show-args` の名前と見比べる |
| `could not convert string to float: 'fast'` | 数でないものを渡した | 数を渡す |
| `invalid condition expression, expected one of [true, 1, false, 0] but got '2'` | `IfCondition` に引数をそのまま渡している | `EqualsSubstitution` で比べた結果を渡す |
| `Parameter file path is not a file: …` の WARNING | YAML の場所が違うか、足した後にビルドしていない。**ノードは既定値で動き続ける** | 場所の綴りを直し、ビルドする |
| YAML の値が効かない（WARNING も出ない） | ノードの名前が名前空間を含んでいないか、引数に負けている | P11 の Step 6、本書の Step 5.3 |
| `could not connect to display` で turtlesim が落ちる | 画面の仕組みが動いていない | [P01](P01_observe_nodes.md) の「うまくいかないとき」 |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. ① `setup.py` の `data_files` に登録していない。② ファイルを足した後に、ビルドしていない。
   どちらも、ビルド自体はエラーにならない。
2. launch ファイルは、起動の指示書を作っているだけで、その時点では引数の値が決まっていないため。
   `LaunchConfiguration` は値そのものではなく、あとで値が入る場所である。
3. 1 回目の名前空間の中に入り、`/turtle1/turtle2/…` になる。`PushRosNamespace` は、重ねて足すためである。
4. 引数を渡さなくても、既定値の `1.0` が渡されているため。`parameters` で後ろに書いたものが勝つので、
   `[YAML, {引数}]` の順なら、いつも引数の値になる。
5. `spawn_client` が、`/spawn` が見つかるまで自分で待つため（P08）。launch が順番を守っているわけではない。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす launch ファイルと、失敗例の launch ファイルをコンテナの一時的なワークスペースで動かし、ノードの名前・2 匹の速さ・引数と YAML の優先順位・ビルドの要否・エラー文を確認済み（turtlesim 1.8.4、rclpy 7.1.12。コードは載せない方針のため省略）。`LaunchConfiguration` を `print` した結果と、Python の `if` で比べると `2` を渡しても偽になることも確認した。亀の動きは画面ではなく速さの値と turtlesim のログで確認したため、ブラウザの見え方は未確認。PyCharm での操作も未確認 |
