# P11 名前空間・リマップ ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 2 時間 |
| 使うもの | turtlesim、P09 の `circle_driver`、P10 の `pose_logger`、ブラウザ（noVNC） |
| 作るもの | 2 匹の亀に、同じ `circle_driver` を 1 つずつ付けて、別々の速さで円を描かせる構成 |
| 前提 | [P09](P09_parameters.md) の `circle_driver` と、[P10](P10_custom_interfaces.md) の `pose_logger` が動くこと |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P11 |
| 対応する公式チュートリアル | 独立した章は無い |

**目的:** 同じノードをいくつ起動しても、ぶつからない構成を作れるようになる。
P01 では、同じ名前のノードが 2 つあると区別できなくなることを見た。今度は、それを避ける。

**コードは自分で書く。** とはいえ、この演習で直すのは**数文字**である。大事なのは、起動のしかたと名前の決まりのほうである。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4、rclpy 7.1.12）で、
条件を満たすノードを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 そのまま 2 つ起動する](#step-1-そのまま-2-つ起動する)
2. [Step 2 コードを変えずに付け替える](#step-2-コードを変えずに付け替える)
3. [Step 3 わざと名前空間を空振りさせる](#step-3-わざと名前空間を空振りさせる)
4. [Step 4 相対名に直す](#step-4-相対名に直す)
5. [Step 5 pose_logger も 2 匹に付ける](#step-5-pose_logger-も-2-匹に付ける)
6. [Step 6 2 匹分の設定を 1 つのファイルにまとめる](#step-6-2-匹分の設定を-1-つのファイルにまとめる)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面を見る |
| **エディタ** | Mac で PyCharm | コードを直す |
| **ターミナル A** | Mac で `./scripts/sh.sh` | turtlesim を動かす（起動したら触らない） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | `turtle1` の担当を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | `turtle2` の担当を動かす |
| **ターミナル D** | Mac で `./scripts/sh.sh` | 確認のコマンド |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル D** で、2 匹目の亀を左下に出す。

```bash
ros2 service call /spawn turtlesim/srv/Spawn "{x: 2.0, y: 2.0, theta: 0.0, name: 'turtle2'}"
```

**ターミナル B と C** の両方で、ビルドしたものを読み込んでおく。

```bash
source install/setup.bash
```

> 💡 `/reset` を呼ぶと `turtle2` も消える。最初からやり直すときは、`/reset` の後にもう一度 `turtle2` を出す。

---

## Step 1 そのまま 2 つ起動する

**ターミナル B と C** の両方で、同じコマンドを打つ。

```bash
ros2 run sim_nodes_py circle_driver
```

**期待される結果（ブラウザ）:** 動くのは `turtle1` だけで、`turtle2` は止まったままである。

**ターミナル D** で、ノードを見る。

```bash
ros2 node list
```

**期待される結果:** P01 で見た警告が出て、同じ名前が 2 行並ぶ。

```
WARNING: Be aware that there are nodes in the graph that share an exact name, which can have unintended side effects.
/circle_driver
/circle_driver
/turtlesim
```

```bash
ros2 topic info /turtle1/cmd_vel
```

**期待される結果:** `Publisher count: 2`。**2 つのノードが、同じ亀に指令を送っている。**

ぶつかっているのは、次の 2 つである。

| ぶつかっているもの | いまの値 | どこで決まっているか |
|---|---|---|
| ノードの名前 | `/circle_driver` | コードの `__init__` |
| トピックの名前 | `/turtle1/cmd_vel` | コードの `create_publisher` |

どちらも**コードに書いた名前**なので、同じコードを動かす限り必ずぶつかる。

確かめたら、**ターミナル C** だけを `Ctrl+C` で止める。

---

## Step 2 コードを変えずに付け替える

### 2.1 リマップ

コードに書いた名前は、**起動するときに別の名前へ付け替えられる**。これを**リマップ**という。

```
--ros-args -r 元の名前:=新しい名前
```

- `--ros-args` は「ここから先は ROS 2 への指示」という印で、1 回だけ書く
- `-r` は、付け替えたい名前の数だけ並べる
- **ノードの名前**を変えるときは、左側に決まった言葉 `__node` を書く（`_` は 2 つ）

### 2.2 2 匹目に付ける

**ターミナル C** で実行する（1 行で打つ）。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __node:=circle_driver2 -r /turtle1/cmd_vel:=/turtle2/cmd_vel -p linear_speed:=1.0
```

`-p` は P09 で使った、パラメータの指定である。速さを 1.0 にするのは、`turtle2` が壁の近くにいて、
2.0 のままだと円が画面からはみ出すためである。

**期待される結果（ブラウザ）:** `turtle1` は大きな円、`turtle2` は小さな円を描く。**コードは 1 文字も変えていない。**

**ターミナル D** で確かめる。

```bash
ros2 node list
```

**期待される結果:** 警告が消え、名前が分かれている。

```
/circle_driver
/circle_driver2
/turtlesim
```

```bash
ros2 node info /circle_driver2
```

**期待される結果（主要な行）:** 送り先が `turtle2` に変わっている。

```
  Publishers:
    ...
    /turtle2/cmd_vel: geometry_msgs/msg/Twist
```

### 2.3 この方法の弱点

目的は果たせたが、**付け替える名前を 1 つずつ全部書く**必要がある。`cmd_vel` 1 つなら書けるが、
トピックが 10 個あるノードを 5 台のロボットに付けるとなると、書き切れない。

**ターミナル C** を `Ctrl+C` で止める。

---

## Step 3 わざと名前空間を空振りさせる

### 3.1 名前空間

**名前空間は、名前の先頭にまとめて付ける「住所」**である。P04 の `turtlesim1`・`turtlesim2` がこれだった。
左側に決まった言葉 `__ns` を書いて指定する。**右側は `/` で始める。**

`turtle2` を住所にすれば、`cmd_vel` もノードの名前も、まとめて `/turtle2/…` になるはずである。

### 3.2 予想して、動かす

**ターミナル B** の `circle_driver` も `Ctrl+C` で止める。両方の亀が止まっている状態にする。

**どちらの亀が動くか**を予想してから、**ターミナル C** で打つ。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle2
```

**期待される結果（ブラウザ）:** 動くのは **`turtle1`** である。`turtle2` は動かない。

**ターミナル D** で調べる。

```bash
ros2 node list
```

```bash
ros2 topic info /turtle2/cmd_vel
```

**期待される結果**

- ノードの名前は `/turtle2/circle_driver` に変わっている。**名前空間は、確かに付いている**
- `/turtle2/cmd_vel` は `Publisher count: 0` である。**送り先は変わっていない**

エラーも警告も出ない。`ros2 node list` だけを見ると、うまくいったように見える。

### 3.3 なぜか

名前の書き方には 3 種類あり、**名前空間が付くかどうかが違う**。
下の表は、ノードの名前が `circle_driver`、名前空間が `/turtle2` のときの例である。

| 種類 | 見分け方 | コードでの書き方 | 実際の名前 |
|---|---|---|---|
| **絶対名** | `/` で始まる | `/turtle1/cmd_vel` | `/turtle1/cmd_vel`（**そのまま**） |
| **相対名** | `/` で始まらない | `cmd_vel` | `/turtle2/cmd_vel` |
| **プライベート名** | `~/` で始まる | `~/status` | `/turtle2/circle_driver/status` |

P06 では、送り先を `/turtle1/cmd_vel` という**絶対名**で書いた。`/` で始まる名前は「もう完全な住所」なので、
名前空間は付かない。

確かめたら、**ターミナル C** を `Ctrl+C` で止める。

---

## Step 4 相対名に直す

### 4.1 条件

| # | 条件 |
|:-:|---|
| 1 | `circle_driver.py` の送り先を、**相対名**にする |
| 2 | 名前空間を `/turtle1` にすると `/turtle1/cmd_vel` に、`/turtle2` にすると `/turtle2/cmd_vel` に送る |
| 3 | そのほかは変えない |

<details>
<summary>ヒント</summary>

直すのは 1 か所だけである。上の表の「相対名」の行を見る。
**名前空間が付け足してくれる分を、コードから消す。**

`/cmd_vel` ではない。先頭に `/` が残っていると、絶対名のままである。

</details>

### 4.2 2 匹に付ける

コードだけの変更なので、ビルドは要らない。**ターミナル B** で `turtle1` に付ける。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle1
```

**ターミナル C** で `turtle2` に付ける。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle2 -p linear_speed:=1.0
```

**期待される結果（ブラウザ）:** 2 匹が、それぞれ別の速さで、大きさの違う円を描く。

**ターミナル D** で確かめる。

```bash
ros2 node list
```

**期待される結果:** ノードの名前も、名前空間のおかげで分かれている。`__node` は要らなかった。

```
/turtle1/circle_driver
/turtle2/circle_driver
/turtlesim
```

```mermaid
flowchart LR
    subgraph N1["名前空間 /turtle1"]
        C1["circle_driver"]
    end
    subgraph N2["名前空間 /turtle2"]
        C2["circle_driver"]
    end
    C1 -->|"/turtle1/cmd_vel"| T["turtlesim"]
    C2 -->|"/turtle2/cmd_vel"| T
classDef default fill:#000,stroke:#fff,color:#fff
class C1,C2,T default
style N1 fill:#1a1a1a,stroke:#fff,color:#fff
style N2 fill:#1a1a1a,stroke:#fff,color:#fff
```

### 4.3 片方だけ変える

名前が分かれたので、**どちらに話しかけるかを選べる**。

```bash
ros2 param set /turtle2/circle_driver angular_speed -1.0
```

**期待される結果（ブラウザ）:** `turtle2` だけが右回りに変わる。`turtle1` は変わらない。

Step 1 の状態では、2 つとも `/circle_driver` なので、片方を選ぶことができなかった。

### 4.4 名前空間を付け忘れると

**ターミナル B と C** を `Ctrl+C` で止め、**ターミナル B** で何も付けずに動かす。

```bash
ros2 run sim_nodes_py circle_driver
```

**期待される結果（ブラウザ）:** どの亀も動かない。

**ターミナル D** で、送り先を調べる。

```bash
ros2 topic info /cmd_vel
```

**期待される結果:** 名前空間が無いので `/cmd_vel` に送っており、受け取る相手がいない。

```
Type: geometry_msgs/msg/Twist
Publisher count: 1
Subscription count: 0
```

> **相対名で書いたノードは、起動する側が住所を決める。** P06 や P09 の手順をもう一度試すときは、
> `--ros-args -r __ns:=/turtle1` を付ける。

ロボット用のノードは、ふつう相対名で書く。`/turtle1` のような特定の相手の名前をコードに書かなければ、
どのロボットにも使い回せるからである。

確かめたら、**ターミナル B** を `Ctrl+C` で止める。

---

## Step 5 pose_logger も 2 匹に付ける

### 5.1 条件

P10 の `pose_logger.py` には、`turtle1` という名前が何か所も書いてある。

| # | 条件 |
|:-:|---|
| 1 | 受け取るトピックと送るトピックを、どちらも相対名（`pose` と `status`）にする |
| 2 | 送る `TurtleStatus` の `name` を、**付けた名前空間から**決める（`/turtle2` なら `turtle2`） |

| API | 役割 |
|---|---|
| `get_namespace()` | そのノードの名前空間を文字列で返す（`Node` のメソッド） |

<details>
<summary>ヒント：name の作り方</summary>

`get_namespace()` が返すのは、先頭に `/` が付いた `/turtle2` である。
Python の文字列のメソッド `strip` に `'/'` を渡すと、前後の `/` を取り除ける。

</details>

### 5.2 確かめる

**ターミナル B と C** で、それぞれ 1 つずつ動かす。

```bash
ros2 run sim_nodes_py pose_logger --ros-args -r __ns:=/turtle1
```

```bash
ros2 run sim_nodes_py pose_logger --ros-args -r __ns:=/turtle2
```

**期待される結果（ターミナル C）:** ログのノード名にも、名前空間が付く（`/` は `.` になる）。

```
[INFO] [...] [turtle2.pose_logger]: x=2.00 y=2.00
```

**ターミナル D** で、`turtle2` のほうを見る（初めてなら先に `source install/setup.bash`）。

```bash
ros2 topic echo --once /turtle2/status
```

**期待される結果（位置は亀のいる場所で変わる）:**

```
name: turtle2
x: 2.0
y: 2.0
near_wall: false
---
```

`name` が `turtle1` のままなら、条件 2 を満たしていない。**トピックの名前だけ直して、中身を直し忘れる**のは、
気づきにくい間違いである。

### 5.3 プライベート名を試す

`status` を `~/status` に変えて、**ターミナル C** を動かし直し、**ターミナル D** で一覧を見る。

```bash
ros2 topic list
```

**期待される結果:** `/turtle2/status` の代わりに、**`/turtle2/pose_logger/status`** ができる。

| 書き方 | 向いているもの |
|---|---|
| `status` | ほかのノードと**共有する**もの（`cmd_vel`・`pose`・`scan` など） |
| `~/status` | **そのノードだけのもの**。同じ住所にほかのノードがいても、ぶつからない |

確かめたら `status` に戻し、**ターミナル B と C** を `Ctrl+C` で止める。

---

## Step 6 2 匹分の設定を 1 つのファイルにまとめる

### 6.1 P09 のファイルは、もう効かない

P09 で作った `circle_driver.yaml` を、名前空間と一緒に渡してみる。**ターミナル B** で実行する。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle1 --params-file src/sim_nodes_py/config/circle_driver.yaml
```

**ターミナル D** で値を見る。

```bash
ros2 param get /turtle1/circle_driver linear_speed
```

**期待される結果:** ファイルには `3.0` と書いてあるのに、**既定値の `2.0` のまま**である。エラーは出ない。

P09 の Step 6.3 で見た「名前が違うと黙って無視される」が、ここで起きている。
ファイルの 1 行目は `/circle_driver:` だが、いまのノードの名前は **`/turtle1/circle_driver`** である。

**ターミナル B** を `Ctrl+C` で止める。

### 6.2 条件

`src/sim_nodes_py/config/` に **`two_turtles.yaml`** を作る。

| # | 条件 |
|:-:|---|
| 1 | **1 つのファイル**に、2 つのノードの設定を書く |
| 2 | `/turtle1/circle_driver` は、`linear_speed` を 3.0、`angular_speed` を 1.5 にする |
| 3 | `/turtle2/circle_driver` は、`linear_speed` を 1.0、`angular_speed` を 1.0 にする |

<details>
<summary>ヒント</summary>

P09 のファイルの形（ノードの名前 → `ros__parameters:` → 値）を、**2 つ続けて並べる**だけである。
2 つ目のノードの名前も、行の先頭から書き始める。

ノードの名前の書き方に迷ったら、動いているノードに `ros2 param dump /turtle1/circle_driver` を打ち、1 行目を見る。

</details>

### 6.3 確かめる

**ターミナル B と C** で、**同じファイル**を渡す。違うのは名前空間だけである。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle1 --params-file src/sim_nodes_py/config/two_turtles.yaml
```

```bash
ros2 run sim_nodes_py circle_driver --ros-args -r __ns:=/turtle2 --params-file src/sim_nodes_py/config/two_turtles.yaml
```

**期待される結果（ブラウザ）:** `turtle1` は大きな円を速く、`turtle2` は小さな円をゆっくり描く。
同じコードと同じファイルから、2 匹が別々に動いている。

> 💡 すべてのノードに同じ値を渡したいときは、ノードの名前の代わりに `/**:` と書く。
> 名前空間に関係なく効くので、配られている設定ファイルでよく見かける。

コマンドが長くなり、ターミナルも何枚も要るようになった。**これを 1 つのファイルにまとめるのが、P14 の launch である。**

終わったら、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、2 匹の亀がそれぞれ別の速さで円を描けば、P11 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. コードに `/scan` と書いてある。名前空間を `/robot1` にして起動すると、実際の名前は何になるか。`scan` と書いてあったら、どうなるか。
2. 他人の作ったノードが、絶対名の `/camera/image` を受け取るように書かれている。
   コードを変えずに `/robot1/camera/image` を受け取らせるには、どう起動するか。
3. 名前空間を付けたのに、思った相手に指令が届かない。`ros2 node list` には正しい名前が出ている。次に何を調べるか。
4. パラメータのファイルを渡していたノードに、名前空間を付けた。ファイルのどこを直すか。直さないと何が起きるか。
5. `status` と `~/status` は、どう使い分けるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| 名前空間を付けたのに、`turtle1` が動く | コードの送り先が絶対名のまま | Step 4。先頭の `/` を消す |
| どの亀も動かない | 名前空間を付け忘れたか、リマップの左側の名前が違う | `ros2 node info <ノード>` の `Publishers` を見て、実際の送り先を確かめる |
| リマップしたのに変わらず、エラーも出ない | 左側の名前がコードと合っていない。または `__ns` の `_` が 1 つしかない | **合わない規則は、黙って無視される。** 綴りを確かめる |
| `Couldn't parse remap rule: '-r __ns:=turtle2'` で落ちる | 名前空間が `/` で始まっていない | `/turtle2` にする |
| `Couldn't parse remap rule: '-r __ns=/turtle2'` で落ちる | `:=` の `:` が無い | `:=` にする |
| `invalid node namespace` を含むエラーで落ちる | 名前空間が `/` で終わっている | 最後の `/` を取る |
| `UnknownROSArgsError` で落ちる | `-r` を書き忘れている | `-r __ns:=/turtle2` にする |
| `This syntax is deprecated` の WARN が出る | `--ros-args` を書き忘れている | `--ros-args -r …` にする |
| 名前空間を付けたら、YAML の値が効かなくなった | ファイルのノードの名前が、名前空間を含んでいない | Step 6 |
| `turtle2` が壁に当たる | 円が画面からはみ出している | 速さを 1.0 にする。`/reset` の後に `turtle2` を出し直す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `/scan` は絶対名なので、`/scan` のまま変わらない。`scan` は相対名なので、`/robot1/scan` になる。
2. リマップで付け替える。`--ros-args -r /camera/image:=/robot1/camera/image` を付けて起動する。
   絶対名には名前空間が効かないので、`__ns` では変えられない。
3. `ros2 node info` の `Publishers` で、実際の送り先を見る。ノードの名前に名前空間が付いていても、
   コードが絶対名なら、トピックの名前は変わっていない。
4. 1 行目のノードの名前を、名前空間を含めた形（`/turtle1/circle_driver:` など）に直す。
   直さないと、エラーも出ずに既定値で動く。
5. ほかのノードと共有するものは `status`（相対名）、そのノードだけのものは `~/status`（プライベート名）にする。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。絶対名・相対名・プライベート名のノードをコンテナの一時的なワークスペースで動かし、ノードとトピックの名前・2 匹の速さ・YAML の効き方・起動の書き間違いごとのエラー文を確認済み（turtlesim 1.8.4、rclpy 7.1.12。コードは載せない方針のため省略）。Step 6.3 の 2 匹が別々の円を描くところは、ブラウザ（noVNC）の画面でも確認した。ほかの Step の動きは、亀の速さの値で確認したため画面では未確認。PyCharm での操作も未確認 |
