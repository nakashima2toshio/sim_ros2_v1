# P03 サービス・パラメータ・アクションの操作 ★1

| 項目 | 内容 |
|---|---|
| ステージ | S1 観察する（CLI のみ・コードは書かない） |
| 難易度 / 目安 | ★1 / 3 時間 |
| 使うもの | turtlesim、`ros2 service`、`ros2 param`、`ros2 action`、ブラウザ（noVNC） |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P03 |
| 対応する公式チュートリアル | Understanding services / Understanding parameters / Understanding actions |

**目的:** トピック以外の 3 つの方式（サービス・パラメータ・アクション）を自分で呼び出し、
**どんなときにどれを使うか**の感覚を掴む。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4）で実行して確かめたものである。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 サービスを調べる](#step-1-サービスを調べる)
2. [Step 2 サービスを呼ぶ](#step-2-サービスを呼ぶ)
3. [Step 3 パラメータを読み書きする](#step-3-パラメータを読み書きする)
4. [Step 4 パラメータを保存して使い回す](#step-4-パラメータを保存して使い回す)
5. [Step 5 アクションを呼ぶ](#step-5-アクションを呼ぶ)
6. [Step 6 アクションを途中で止める](#step-6-アクションを途中で止める)
7. [Step 7 4 つの方式を比べる](#step-7-4-つの方式を比べる)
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
| **ターミナル B** | Mac で `./scripts/sh.sh` | Step 6 で teleop を動かす。それまでは使わない |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 呼び出しのコマンドを打つ |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

ターミナル A には、呼び出しを受けた turtlesim 側のログが出る。ときどき見ながら進める。

---

## Step 1 サービスを調べる

**サービスは「頼むと、1 回だけ返事が来る」方式**である。

### 1.1 一覧を見る

**ターミナル C** で実行する。

```bash
ros2 service list -t
```

**期待される結果（主要な行）:**

```
/clear [std_srvs/srv/Empty]
/kill [turtlesim/srv/Kill]
/reset [std_srvs/srv/Empty]
/spawn [turtlesim/srv/Spawn]
/turtle1/set_pen [turtlesim/srv/SetPen]
/turtle1/teleport_absolute [turtlesim/srv/TeleportAbsolute]
/turtle1/teleport_relative [turtlesim/srv/TeleportRelative]
```

この後ろに、`/turtlesim/` で始まるサービスが続く。その多くは、Step 3 で使う `ros2 param` が
裏で呼んでいるパラメータ用のサービスである。

### 1.2 型を調べる

亀を増やす `/spawn` の型を調べる。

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

**`---` の上が頼むときに渡すもの（リクエスト）、下が返事（レスポンス）**である。
トピックの型には `---` が無かった（P02 の Step 3）。ここが形の上での違いになる。

---

## Step 2 サービスを呼ぶ

### 2.1 亀を増やす

**ターミナル C** で実行する。

```bash
ros2 service call /spawn turtlesim/srv/Spawn "{x: 2.0, y: 2.0, theta: 0.0, name: 'turtle2'}"
```

**期待される結果（ターミナル C）:**

```
waiting for service to become available...
requester: making request: turtlesim.srv.Spawn_Request(x=2.0, y=2.0, theta=0.0, name='turtle2')

response:
turtlesim.srv.Spawn_Response(name='turtle2')
```

**期待される結果（ターミナル A）:**

```
[INFO] [...] [turtlesim]: Spawning turtle [turtle2] at x=[2.000000], y=[2.000000], theta=[0.000000]
```

**期待される結果（ブラウザ）:** 左下に 2 匹目の亀が現れる。

2 匹目の亀のトピックも増えている。

```bash
ros2 topic list
```

**期待される結果:** `/turtle2/cmd_vel`・`/turtle2/color_sensor`・`/turtle2/pose` が増えている。

P02 で使った `pub` で、2 匹目だけを動かす。

```bash
ros2 topic pub --once /turtle2/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}}"
```

**期待される結果（ブラウザ）:** 2 匹目だけが線を描いて前に進む。

### 2.2 失敗する頼み方をしてみる

同じ名前でもう一度頼む。

```bash
ros2 service call /spawn turtlesim/srv/Spawn "{x: 3.0, y: 3.0, name: 'turtle2'}"
```

**期待される結果（ターミナル C、最後の行）:** `name` が空で返ってくる。

```
turtlesim.srv.Spawn_Response(name='')
```

**期待される結果（ターミナル A）:**

```
[ERROR] [...] [turtlesim]: A turtle named [turtle2] already exists
```

**返事が来たことと、頼みごとが成功したことは別**である。成功したかどうかは、返事の中身で判断する。

### 2.3 線を消す・亀を消す・最初に戻す

`/clear` は、渡すものも返すものも無いサービスである。

```bash
ros2 service call /clear std_srvs/srv/Empty
```

**期待される結果（ブラウザ）:** 線だけが消える。亀の位置は変わらない。

```bash
ros2 service call /kill turtlesim/srv/Kill "{name: 'turtle2'}"
```

**期待される結果（ブラウザ）:** 2 匹目の亀が消える。

すべてを最初の状態に戻すには `/reset` を使う。いまは呼ばなくてよい。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

---

## Step 3 パラメータを読み書きする

**パラメータは、ノードが持っている設定値**である。動いているノードの設定を、外から読み書きできる。

### 3.1 一覧と値を見る

**ターミナル C** で実行する。

```bash
ros2 param list
```

**期待される結果（主要な行）:**

```
/turtlesim:
  background_b
  background_g
  background_r
  holonomic
  ...
  use_sim_time
```

```bash
ros2 param get /turtlesim background_r
```

**期待される結果:**

```
Integer value is: 69
```

`background_r`・`background_g`・`background_b` は背景色の赤・緑・青で、
はじめは 69・86・255（青）になっている。

### 3.2 値を変える

```bash
ros2 param set /turtlesim background_r 150
```

**期待される結果（ターミナル C）:**

```
Set parameter successful
```

**期待される結果（ブラウザ）:** 背景がすぐに**紫色**に変わる。

> 💡 「背景色を変えたら `/clear` を呼ぶ」と説明している資料もあるが、
> このコンテナの turtlesim では、`/clear` を呼ばなくても変わる。

### 3.3 決められた範囲を調べる

```bash
ros2 param describe /turtlesim background_r
```

**期待される結果:**

```
Parameter name: background_r
  Type: integer
  Description: Red channel of the background color
  Constraints:
    Min value: 0
    Max value: 255
    Step: 1
```

範囲の外の値を入れてみる。

```bash
ros2 param set /turtlesim background_r 300
```

**期待される結果:**

```
Setting parameter failed: Parameter {background_r} doesn't comply with integer range.
```

型の違う値（`red` など）を入れても、同じように断られる。
**値の確認はノード側が行う**ので、呼び出す側が間違えても、おかしな値は設定されない。
自分のノードでこの仕組みを作るのは P09 である。

---

## Step 4 パラメータを保存して使い回す

### 4.1 いまの値をファイルに保存する

**ターミナル C** で実行する。

```bash
ros2 param dump /turtlesim > /tmp/turtlesim.yaml
cat /tmp/turtlesim.yaml
```

**期待される結果（主要な行）:**

```
/turtlesim:
  ros__parameters:
    background_b: 255
    background_g: 86
    background_r: 150
    holonomic: false
```

保存先の `/tmp` はコンテナの中にある。コンテナを作り直すと消えるが、この演習ではそれでよい。

### 4.2 再起動すると元に戻ることを確かめる

**ターミナル A** で `Ctrl+C` を押して turtlesim を止め、もう一度起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**期待される結果（ブラウザ）:** 背景が**青に戻っている**。

`ros2 param set` で変えた値は、**そのノードが動いている間だけ**有効である。

### 4.3 保存した値で起動する

**ターミナル A** で `Ctrl+C` を押して止め、保存したファイルを渡して起動する。

```bash
ros2 run turtlesim turtlesim_node --ros-args --params-file /tmp/turtlesim.yaml
```

**期待される結果（ブラウザ）:** 起動した時点で背景が**紫色**になっている。

**設定をファイルに分けておけば、プログラムを変えずに動きを変えられる。**
この形は、launch（P14）や Nav2 の設定（S5）でも使う。

> 💡 動いているノードにファイルの値を読み込ませる `ros2 param load /turtlesim /tmp/turtlesim.yaml` もある。
> 起動後には変えられないパラメータについて `... because it is read-only` と失敗が並ぶが、
> `background_r` などは設定される。

---

## Step 5 アクションを呼ぶ

**アクションは、時間のかかる仕事を頼む方式**である。途中経過が届き、途中で取り消せる。

### 5.1 アクションを調べる

**ターミナル C** で実行する。

```bash
ros2 action list -t
```

**期待される結果:**

```
/turtle1/rotate_absolute [turtlesim/action/RotateAbsolute]
```

```bash
ros2 action info /turtle1/rotate_absolute
```

**期待される結果:**

```
Action: /turtle1/rotate_absolute
Action clients: 0
Action servers: 1
    /turtlesim
```

```bash
ros2 interface show turtlesim/action/RotateAbsolute
```

**期待される結果:**

```
# The desired heading in radians
float32 theta
---
# The angular displacement in radians to the starting position
float32 delta
---
# The remaining rotation in radians
float32 remaining
```

`---` が 2 つあり、3 つの部分に分かれる。

| 部分 | 名前 | 意味 | この例 |
|:-:|---|---|---|
| 1 | Goal | 頼む内容 | `theta`: 向きたい角度（ラジアン） |
| 2 | Result | 終わったときの結果 | `delta`: 回った量 |
| 3 | Feedback | 途中経過 | `remaining`: 残りの角度 |

### 5.2 亀を回す

```bash
ros2 action send_goal /turtle1/rotate_absolute turtlesim/action/RotateAbsolute "{theta: 1.57}"
```

**期待される結果（ターミナル C。ID は毎回変わる）:**

```
Waiting for an action server to become available...
Sending goal:
     theta: 1.57

Goal accepted with ID: df35599708cf4e2993f223f72599f98e

Result:
    delta: -1.5520000457763672

Goal finished with status: SUCCEEDED
```

**期待される結果（ブラウザ）:** 亀が 1〜2 秒かけてゆっくり上を向く。

角度はラジアンで、0 が右、1.57（90 度）が上、3.14（180 度）が左、-1.57 が下である。
いまの角度からの回転量ではなく、**最終的に向く角度**を指定する。

### 5.3 途中経過を見る

`--feedback` を付けて、下を向かせる。

```bash
ros2 action send_goal /turtle1/rotate_absolute turtlesim/action/RotateAbsolute "{theta: -1.57}" --feedback
```

**期待される結果（ターミナル C）:** 回っている間、`remaining` が 0 に近づきながら流れ続ける。

```
Feedback:
    remaining: -3.122000217437744
...
Feedback:
    remaining: -0.018000006675720215

Result:
    delta: 3.1040000915527344

Goal finished with status: SUCCEEDED
```

---

## Step 6 アクションを途中で止める

### 6.1 取り消す

**ターミナル B** で teleop を起動する。

```bash
ros2 run turtlesim turtle_teleop_key
```

teleop では、`F` の周りの 8 つのキーがアクションの呼び出しに割り当てられている。
キーの位置が、そのまま向きになっている。

| | 左 | 中 | 右 |
|---|:-:|:-:|:-:|
| 上 | `E` 左上 | `R` 上 | `T` 右上 |
| 中 | `D` 左 | **`F` 取り消し** | `G` 右 |
| 下 | `C` 左下 | `V` 下 | `B` 右下 |

**ターミナル B をクリックして**、`G` を押して亀が右を向くまで待つ。
次に `D` を押し、**回っている途中で** `F` を押す。大文字にする必要はない。

**期待される結果（ブラウザ）:** 亀が途中の向きで止まる。

**期待される結果（ターミナル A）:**

```
[INFO] [...] [turtlesim]: Rotation goal canceled
```

### 6.2 終わる前に次を頼む

`D` を押し、**回っている途中で** `G` を押す。

**期待される結果（ターミナル A）:**

```
[WARN] [...] [turtlesim]: Rotation goal received before a previous goal finished. Aborting previous goal
[INFO] [...] [turtlesim]: Rotation goal completed successfully
```

turtlesim は、**前の仕事を打ち切って、新しい仕事を優先する**。
これはアクション全体の決まりではなく、turtlesim がそう作られているためである。
どう振る舞うかは、アクションを受ける側のノードが決める（P12）。

### 6.3 後片付け

ターミナル B と A で `Ctrl+C` を押して、teleop と turtlesim を止める。
コンテナは止めなくてよい（次の P04 でそのまま使う）。

---

## Step 7 4 つの方式を比べる

P02 のトピックと合わせて、4 つの方式がそろった。**先に自分で表の「?」を埋めてから**、下を開く。

| 方式 | 返事 | 途中経過 | 取り消し | turtlesim での例 |
|---|:-:|:-:|:-:|---|
| トピック | ? | ? | ? | `/turtle1/cmd_vel` |
| サービス | ? | ? | ? | `/spawn` |
| アクション | ? | ? | ? | `/turtle1/rotate_absolute` |
| パラメータ | ? | ? | ? | `background_r` |

<details>
<summary>答え</summary>

| 方式 | 返事 | 途中経過 | 取り消し | 向いているもの |
|---|:-:|:-:|:-:|---|
| トピック | なし | なし | なし | 流れ続けるデータ |
| サービス | 1 回 | なし | できない | すぐ終わる頼みごと |
| アクション | 最後に結果 | あり | できる | 時間のかかる仕事 |
| パラメータ | 設定できたか | なし | なし | ノードの設定値 |

</details>

選び方の流れは [`docs/ros2_essentials.md` 2 章](../docs/ros2_essentials.md#2-通信-4-方式の使い分け) に
図でまとめてある。

---

## 到達確認

次の 4 問に答えられたら P03 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. なぜ亀の**回転はアクション**で、亀の**出現（`/spawn`）はサービス**なのか。
2. 型の定義に出てくる `---` の数は、メッセージ・サービス・アクションでそれぞれいくつか。何を区切っているか。
3. `ros2 param set` で変えた背景色を、次に起動したときも使うにはどうすればよいか。
4. サービスから返事が来た。頼みごとは成功したと言えるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `waiting for service to become available...` のまま進まない | サービス名の綴りが違うか、turtlesim が動いていない | `Ctrl+C` で止め、`ros2 service list` で名前を確かめる |
| `/spawn` の返事が `name=''` になる | 同じ名前の亀がすでにいる | 別の名前にするか、`name` を省いて自動で付けさせる |
| `/kill` を呼んだのに亀が消えない | 亀の名前が違う（返事は同じ形で返ってくる） | ターミナル A に `Tried to kill turtle [...], which does not exist` が出ていないか確かめる |
| `Setting parameter failed: ...` | 範囲の外・型の違い・存在しない名前 | `ros2 param describe` と `ros2 param list` で確かめる |
| 背景色が青に戻った | turtlesim を再起動した | Step 4.3 のように `--params-file` を付けて起動する |
| 亀がほとんど回らずに `SUCCEEDED` になる | すでに指定した向きを向いている | 違う角度を指定する。`theta` は回転量ではなく最終的な向きである |
| `F` を押しても止まらない | すでに回り終えているか、ターミナル B が選ばれていない | ターミナル B をクリックし、反対側まで回る `G` → `D` で試す |
| `send_goal` を `Ctrl+C` で止めたら `Executor is already spinning` と出る | 取り消しは送られるが、コマンド側の後始末でこの表示になる。取り消しが間に合わず、最後まで回ることもある | 取り消しを試すときは、Step 6 のように teleop の `F` を使う |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. 回転は**終わるまでに時間がかかり**、途中経過を知りたい・途中で止めたいことがあるので、アクションが向く。
   出現は**一瞬で終わり**、途中経過も取り消しも要らない。付けられた名前を 1 回受け取れれば足りるので、
   サービスが向く。
2. メッセージは 0、サービスは 1、アクションは 2。サービスではリクエストとレスポンスを、
   アクションでは Goal・Result・Feedback を区切っている。
3. `ros2 param dump` でファイルに保存し、`--ros-args --params-file <ファイル>` を付けて起動する。
4. 言えない。返事が来たのは、処理が終わったことを示すだけである。
   `/spawn` のように、失敗を返事の中身（空の `name`）で知らせるものがある。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。コマンドの出力とログは実機（turtlesim 1.8.4）で確認済み。`/spawn`・`/clear`・背景色の見え方は、コンテナ内の仮想画面の画像で確認。背景色が `/clear` なしで変わることは、Jazzy 版のソース（`turtlesim/src/turtle_frame.cpp`）でも確認。teleop のキーと向きの対応は、同じくソース（`turtlesim/tutorials/teleop_turtle_key.cpp`）で確認。亀が回る様子と、noVNC のブラウザ経由の見え方は未確認 |
