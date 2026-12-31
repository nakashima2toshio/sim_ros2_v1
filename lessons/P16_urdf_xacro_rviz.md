# P16 URDF・xacro・RViz2 ★3

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★3 / 6 時間 |
| 使うもの | `xacro`、`check_urdf`、`robot_state_publisher`、`joint_state_publisher_gui`、RViz2、ブラウザ（noVNC） |
| 作るもの | `sim_description` パッケージ：差動二輪ロボット `sim_robot` の xacro、表示用の launch、RViz2 の設定 |
| 前提 | [P14](P14_launch.md) の launch と、[P15](P15_tf2.md) の TF |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P16 |
| 対応する公式チュートリアル | Intermediate「URDF」の子章 ／ RViz「RViz User Guide」 |

**目的:** ロボットの形・関節・センサの位置を記述し、RViz2 で確認する。
ここで作るロボットは、P19 で Gazebo に置き、P28 まで使い続ける。

**モデルは自分で書く。** 本書に載せるのは、寸法・条件・書き方の決まり・段階的なヒントまでで、
完成したファイルは載せない。

本書のコマンドの出力とエラー文は、このプロジェクトのコンテナ（xacro 2.1.1、robot_state_publisher 3.3.4、
rviz2 14.1.23）で、条件を満たすモデルを作って確かめた。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 入れ物を作る](#step-1-入れ物を作る)
2. [Step 2 車体だけのロボットを書く](#step-2-車体だけのロボットを書く)
3. [Step 3 重さと慣性を付ける](#step-3-重さと慣性を付ける)
4. [Step 4 残りの部品を付ける](#step-4-残りの部品を付ける)
5. [Step 5 モデルを TF にする](#step-5-モデルを-tf-にする)
6. [Step 6 RViz2 で見て、車輪を回す](#step-6-rviz2-で見て車輪を回す)
7. [Step 7 わざと壊す](#step-7-わざと壊す)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | RViz2 と、関節を動かす小さな画面を見る（Step 5 から） |
| **エディタ** | Mac で PyCharm | xacro・launch・`setup.py` を書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | launch を動かす（Step 5 から） |
| **ターミナル B** | Mac で `./scripts/sh.sh` | パッケージの作成・ビルド・確認 |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、断りがなければ `/workspace/ros2_ws` で打つ。

---

## Step 1 入れ物を作る

### 1.1 パッケージを作る

**ターミナル B** で実行する。`Your Name` と `you@example.com` は、P05 と同じものに置き換える。

```bash
cd /workspace/ros2_ws/src
```

```bash
ros2 pkg create sim_description --build-type ament_python --license Apache-2.0 --maintainer-name "Your Name" --maintainer-email you@example.com
```

```bash
mkdir -p sim_description/urdf sim_description/launch sim_description/rviz
```

```bash
cd /workspace/ros2_ws
```

**このパッケージに Python のノードは無い。** 中身は、モデルと launch と設定のファイルだけである。
Mac の `ros2_ws/src/sim_description/` に、`urdf`・`launch`・`rviz` の 3 つのフォルダが見えることを確かめる。

### 1.2 配るファイルを登録する

| # | 条件 |
|:-:|---|
| 1 | `setup.py` の `data_files` に、`urdf`・`launch`・`rviz` の中身を登録する（P14 の launch と同じ書き方で、3 フォルダ分） |
| 2 | `package.xml` に、`<exec_depend>` で `xacro`・`robot_state_publisher`・`joint_state_publisher_gui`・`rviz2` を足す |

`<exec_depend>` は「ビルドには要らないが、動かすときに要る」という意味である。

---

## Step 2 車体だけのロボットを書く

一度に全部書かず、**小さく書いて確かめ、足していく**。

### 2.1 URDF の部品

**URDF** は、ロボットの形を書く XML である。部品は 2 種類しかない。

| 部品 | 意味 | 例 |
|---|---|---|
| **link**（リンク） | 硬い部品。形・当たり判定・重さを持つ | 車体、車輪、LiDAR |
| **joint**（関節） | 2 つの link のつなぎ方。親・子・位置・種類を持つ | 車体と車輪の間 |

link の中には、役割の違う 3 つの箱がある。

| 要素 | 何に使うか | 使うもの |
|---|---|---|
| `<visual>` | **見た目** | RViz2 と Gazebo |
| `<collision>` | **当たり判定** | Gazebo（P19） |
| `<inertial>` | **重さと、回りにくさ（慣性）** | Gazebo（P19） |

RViz2 が見るのは、ほとんど `<visual>` だけである。だから**`<collision>` と `<inertial>` を忘れても、
この演習では何も起きない。** 困るのは P19 である。ここで付けておく（Step 7.3 で、忘れるとどうなるかを見る）。

### 2.2 xacro で書く

URDF には変数も計算も無い。同じ数字を何度も書くことになるので、ふつうは **xacro** で書き、URDF へ変換する。

| 書き方 | 意味 |
|---|---|
| `<robot name="..." xmlns:xacro="http://www.ros.org/wiki/xacro">` | 一番外側。`xmlns:xacro` は「`xacro:` で始まるものは xacro の命令」という宣言 |
| `<xacro:property name="名前" value="値"/>` | 変数を決める |
| `${名前}`、`${名前/2 + 0.01}` | 変数や計算の結果を埋め込む。`pi` は初めから使える |
| `<xacro:macro name="名前" params="引数1 引数2">` … `</xacro:macro>` | 部品のひな形を作る |
| `<xacro:名前 引数1="..." 引数2="..."/>` | ひな形を使う |

長さは **m**、角度は**ラジアン**、重さは **kg** で書く。

### 2.3 寸法

横から見た配置は、次のとおりである（左が後ろ、右が前）。

```
              ┌──┐  lidar_link
     ┌────────┴──┴────────┐
     │      base_link     │■ camera_link
     │   ／＼             │
     └──│ ● │────────○──┘
         ＼／           caster_link
  ───────┴─────────────────  地面
       base_footprint
```

| 名前 | 意味 | 位置 |
|---|---|---|
| `base_footprint` | **地面に落ちた、ロボットの影の点**。形も重さも無い | 左右の車輪の真ん中の、真下の地面 |
| `base_link` | 車体 | `base_footprint` の真上、高さ 0.08 m |

- 車体は、長さ 0.30・幅 0.20・高さ 0.10 m の箱で、重さは 2.0 kg
- 箱の中心は `base_link` の位置ではなく、そこから**前へ 0.05 m** ずらす。車輪が中央より後ろに付く形になる

**`base_link` を車輪の真上に置く理由:** 差動二輪のロボットは、左右の車輪の真ん中を軸に回る。
基準の点をそこに置いておくと、P19 以降で「その場で回ったのに、位置がずれた」という計算をせずに済む。

### 2.4 条件

`urdf/sim_robot.urdf.xacro` を作る。

| # | 条件 |
|:-:|---|
| 1 | ロボットの名前は `sim_robot` |
| 2 | `base_footprint`（中身の無い link）と `base_link` があり、`fixed`（動かない）の関節でつながる |
| 3 | 車体の `<visual>` と `<collision>` は、同じ大きさ・同じ位置にする |
| 4 | 寸法は `xacro:property` で決め、**同じ数字を 2 回書かない** |
| 5 | 車体に色を付ける |

| 要素 | 書き方 |
|---|---|
| 位置と向き | `<origin xyz="前 左 上" rpy="0 0 0"/>` |
| 箱 | `<geometry><box size="長さ 幅 高さ"/></geometry>` |
| 色 | 先頭で `<material name="blue"><color rgba="赤 緑 青 不透明度"/></material>`（0〜1）と決め、`<visual>` の中で `<material name="blue"/>` |
| 関節 | `<joint name="..." type="fixed">` の中に `<parent link="..."/>`・`<child link="..."/>`・`<origin .../>` |

<details>
<summary>ヒント 1：同じ「位置」でも、書く場所が 2 つある</summary>

- **関節の `<origin>`**：親の link から見て、子の link の基準点がどこにあるか。TF になる
- **`<visual>` や `<collision>` の中の `<origin>`**：その link の基準点から見て、**形の中心**がどこにあるか。TF には出ない

高さ 0.08 は前者、前へ 0.05 は後者である。

</details>

<details>
<summary>ヒント 2：ファイルの並び</summary>

`<?xml version="1.0"?>` → `<robot ...>` → `xacro:property` → `<material>` → link と関節 → `</robot>` の順に書く。
`base_footprint` は中身が無いので、`<link name="base_footprint"/>` の 1 行で足りる。

</details>

### 2.5 変換して確かめる

**ターミナル B** で、xacro を URDF に変換する。

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro > /tmp/sim_robot.urdf
```

**期待される結果:** 何も表示されない。何か出たら、書き間違いである（[うまくいかないとき](#うまくいかないとき)）。

次に、URDF として正しいかを調べる。

```bash
check_urdf /tmp/sim_robot.urdf
```

**期待される結果:**

```
robot name is: sim_robot
---------- Successfully Parsed XML ---------------
root Link: base_footprint has 1 child(ren)
    child(1):  base_link
```

**この 2 つを、直すたびに打つ。** RViz2 を開くより速く、間違いの場所も分かる。

---

## Step 3 重さと慣性を付ける

### 3.1 慣性とは

`<inertial>` には、重さのほかに**慣性モーメント**（回しにくさ）を書く。同じ重さでも、
長いものほど、端を持って回しにくい。Gazebo は、この値で「力を加えたら、どれだけ回るか」を計算する。

形が箱・円柱・球なら、式で求まる（m は重さ）。

| 形 | ixx | iyy | izz |
|---|---|---|---|
| 箱（x・y・z の長さ） | m(y² + z²) / 12 | m(x² + z²) / 12 | m(x² + y²) / 12 |
| 円柱（半径 r、高さ h。軸は z） | m(3r² + h²) / 12 | ixx と同じ | m r² / 2 |
| 球（半径 r） | 2 m r² / 5 | ixx と同じ | ixx と同じ |

残りの `ixy`・`ixz`・`iyz` は、形の中心に置いた対称な形なら **0** である。

### 3.2 条件

| # | 条件 |
|:-:|---|
| 1 | 箱・円柱・球の `<inertial>` を作るマクロを、1 つずつ用意する。引数は重さと大きさ |
| 2 | 式は `${...}` の中に書き、**計算した数字を手で書かない** |
| 3 | `base_link` に、箱のマクロで `<inertial>` を付ける |
| 4 | `<inertial>` の位置は、`<visual>` と同じ（形の中心）にする |

`<inertial>` の形は次のとおりである。

```xml
<inertial>
  <origin xyz="0 0 0" rpy="0 0 0"/>
  <mass value="..."/>
  <inertia ixx="..." ixy="0" ixz="0" iyy="..." iyz="0" izz="..."/>
</inertial>
```

<details>
<summary>ヒント：マクロに位置も渡す</summary>

車体は、形の中心が `base_link` からずれている。位置も渡せるようにする。やり方は 2 つある。

- 引数に `x_offset` のような数字を足す
- 引数を `*origin` と書いて、**要素ごと**受け取る。使う側は `<xacro:...>` と `</xacro:...>` の間に `<origin .../>` を書き、
  マクロの中では `<xacro:insert_block name="origin"/>` と書いた場所に、それが入る

後者のほうが、Step 4 で車輪の向きも渡せて便利である。

`x` や `y` を引数の名前にすると、式が上の表と同じ見た目になる。2 乗は `x*x` と書ける。

</details>

### 3.3 確かめる

変換し直して、車体の慣性を見る。

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro > /tmp/sim_robot.urdf
```

```bash
grep "<inertia " /tmp/sim_robot.urdf
```

**期待される結果（小数の最後の桁は、式の書き方で変わる）:**

```
      <inertia ixx="0.008333333333333335" ixy="0" ixz="0" iyy="0.016666666666666666" iyz="0" izz="0.021666666666666667"/>
```

`izz`（上から見て回す）が一番大きく、`ixx`（前後の軸で転がす）が一番小さい。長さ 0.30・幅 0.20・高さ 0.10 の箱を
思い浮かべて、納得できるか考える。

---

## Step 4 残りの部品を付ける

### 4.1 部品表

すべて `base_link` の子にする。**高さは地面から測った値**なので、関節に書くときは `base_link` の高さを引く。

| link | 形と大きさ（m） | 重さ | 形の中心の位置（`base_footprint` から） | 関節 |
|---|---|---|---|---|
| `left_wheel_link` | 円柱：半径 0.05、幅 0.03 | 0.2 kg | 前後 0、**左へ 0.115**、高さは下の条件 3 | `left_wheel_joint`、`continuous` |
| `right_wheel_link` | 同じ | 0.2 kg | 前後 0、**右へ 0.115** | `right_wheel_joint`、`continuous` |
| `caster_link` | 球：半径 0.015 | 0.05 kg | 前へ 0.15、左右 0 | `fixed` |
| `lidar_link` | 円柱：半径 0.04、高さ 0.04 | 0.1 kg | **車体の箱の中心**の真上。車体の上の面に載せる | `fixed` |
| `camera_link` | 箱：0.02 × 0.05 × 0.03 | 0.05 kg | 車体の前の面に付ける。高さ 0.10 | `fixed` |

`continuous` は「どこまでも回る関節」である。左右の車輪の間隔は 0.23 m になる。

### 4.2 条件

| # | 条件 |
|:-:|---|
| 1 | 5 つの link すべてに、`<visual>`・`<collision>`・`<inertial>` を付ける |
| 2 | 車輪は**マクロを 1 つ**作り、左右で 2 回使う |
| 3 | **車輪とキャスタの下の端が、ちょうど地面（高さ 0）に付く** |
| 4 | 車輪の関節は、**y 軸**を軸に回る（`<axis xyz="0 1 0"/>`） |
| 5 | 車輪は、転がる向きに立っている |

条件 3 を外すと、P19 で地面にめり込んだ状態や、浮いた状態から始まる。

> 車輪の `<collision>` は、いまは見た目と同じ円柱でよい。P19 で実際に走らせ、`/odom` とのずれを見てから見直す。

**1 つ足すたびに、2.5 の 2 つのコマンドで確かめる。**

<details>
<summary>ヒント 1：車輪の高さ</summary>

車輪の中心は、地面から半径の分だけ上にある。`base_link` はそれより高いので、関節の z は**マイナス**になる。
数字を計算して書くのではなく、`${車輪の半径 - 車体の高さ}` のように、変数の式で書く。後で寸法を変えても崩れない。

</details>

<details>
<summary>ヒント 2：車輪を立てる</summary>

URDF の円柱は、**z 軸の向きに立った缶**として置かれる。そのままだと、車輪は寝ている。
`<visual>`・`<collision>`・`<inertial>` の 3 つの `<origin>` で、x 軸のまわりに 90 度（`${pi/2}`）回す。

**関節の `<origin>` は回さない。** 回すと link の座標系ごと倒れ、`<axis>` の「y 軸」も一緒に倒れてしまう。

</details>

<details>
<summary>ヒント 3：左右の違い</summary>

違うのは、名前（`left` / `right`）と、y の符号だけである。この 2 つを引数にする。
名前は `name="${side}_wheel_link"` のように、文字列の途中にも埋め込める。

</details>

### 4.3 確かめる

```bash
check_urdf /tmp/sim_robot.urdf
```

**期待される結果（子は名前の順に並ぶ）:**

```
robot name is: sim_robot
---------- Successfully Parsed XML ---------------
root Link: base_footprint has 1 child(ren)
    child(1):  base_link
        child(1):  camera_link
        child(2):  caster_link
        child(3):  left_wheel_link
        child(4):  lidar_link
        child(5):  right_wheel_link
```

**5 つとも出ているか、数える。** 1 つ足りなくてもエラーにはならない（Step 7.1）。

---

## Step 5 モデルを TF にする

### 5.1 robot_state_publisher

`robot_state_publisher` は、URDF を受け取って、link どうしの位置を **TF として配る**ノードである。
P15 では自分で TF を配ったが、ロボットの体の中の TF は、このノードに任せる。

```mermaid
flowchart LR
    X["sim_robot.urdf.xacro"] -->|"xacro"| R["robot_state_publisher"]
    J["joint_state_publisher_gui"] -->|"/joint_states<br/>関節の角度"| R
    R -->|"/tf_static - 固定の関節<br/>/tf - 動く関節"| V["RViz2"]
    R -->|"/robot_description<br/>URDF の全文"| V
classDef default fill:#000,stroke:#fff,color:#fff
class X,R,J,V default
```

### 5.2 条件

`launch/display.launch.py` を作る。**まずは `robot_state_publisher` だけ**を起動する。

| # | 条件 |
|:-:|---|
| 1 | `robot_state_publisher` を起動し、パラメータ `robot_description` に、**xacro で変換した URDF の全文**を渡す |
| 2 | xacro のファイルは、パッケージの場所から探す（`/workspace/...` と直接書かない） |

| API | 役割 |
|---|---|
| `Command(['xacro ', パス])` | コマンドを実行し、その出力を値として使う（`launch.substitutions`） |
| `ParameterValue(値, value_type=str)` | 「これは文字列である」と明示する（`launch_ros.parameter_descriptions`） |
| `FindPackageShare` / `PathJoinSubstitution` | パッケージの中のファイルを指す（P14） |

`Command` の `'xacro '` は、**最後に空白が要る**。空白が無いと、`xacro/workspace/...` という 1 つの名前になってしまう。

<details>
<summary>ヒント：組み立て方</summary>

内側から順に作る。`PathJoinSubstitution` でファイルの場所 → `Command` に渡す → `ParameterValue` で包む →
`Node(...)` の `parameters` に、`{'robot_description': ...}` という辞書を 1 つ入れたリストとして渡す。

</details>

### 5.3 動かす

**ターミナル B** でビルドする。

```bash
colcon build --symlink-install --packages-select sim_description
```

**ターミナル A** で起動する。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_description display.launch.py
```

**期待される結果（主要な行）:**

```
[INFO] [robot_state_publisher-1]: process started with pid [...]
[robot_state_publisher-1] [INFO] [...] [robot_state_publisher]: Robot initialized
```

### 5.4 固定の関節と、動く関節

**ターミナル B** で、地面から見た LiDAR の位置を引く。

```bash
ros2 run tf2_ros tf2_echo base_footprint lidar_link
```

**期待される結果:** 部品表どおりの位置になる。`Ctrl+C` で止める。

```
At time 0.0
- Translation: [0.050, 0.000, 0.150]
```

`base_footprint` から直接 `lidar_link` を引いたが、関節は `base_link` を通っている。間の計算は tf2 がする。

`camera_link` も引き、`[0.210, 0.000, 0.100]` になることを確かめる。違っていたら、関節の `<origin>` を見直す。

次に、車輪を引く。

```bash
ros2 run tf2_ros tf2_echo base_link left_wheel_link
```

**期待される結果:** いつまで待っても、位置が出ない。

```
[INFO] [...] [tf2_echo]: Waiting for transform base_link ->  left_wheel_link: Invalid frame ID "left_wheel_link" passed to canTransform argument source_frame - frame does not exist
```

**URDF には車輪があるのに、TF には無い。** 固定の関節は URDF だけで位置が決まるが、`continuous` の関節は
**いまの角度**が分からないと決まらない。`robot_state_publisher` は、角度を `/joint_states` で待っている。

### 5.5 角度を流す

launch に、`joint_state_publisher_gui`（パッケージ名も実行ファイル名も同じ）を足し、**ターミナル A** で起動し直す。

**期待される結果（ブラウザ）:** `Joint State Publisher` という小さな画面が開き、
`left_wheel_joint` と `right_wheel_joint` のスライダーが 1 本ずつ並ぶ。

もう一度、**ターミナル B** で `base_link` から `left_wheel_link` を引く。

**期待される結果:** 今度は出る。高さの `-0.030` は、車輪の中心（0.05）から `base_link`（0.08）を引いた値である。

```
- Translation: [0.000, 0.115, -0.030]
```

> 角度を流す役は、場面によって変わる。ここでは GUI のスライダー、P19 では Gazebo、実機ではモーターのドライバである。
> `robot_state_publisher` は、どれでも同じように使える。

---

## Step 6 RViz2 で見て、車輪を回す

### 6.1 表示を組み立てる

launch を動かしたまま、**ターミナル B** で RViz2 を起動する。

```bash
rviz2
```

ブラウザに RViz2 の画面が出る。左側の `Displays` で、次の順に設定する。

| # | 操作 | 期待される結果 |
|:-:|---|---|
| 1 | `Global Options` の `Fixed Frame` を `base_footprint` にする | 既定の `map` のままだと、`Global Status` がエラーになっている。直すと `Ok` になる |
| 2 | 左下の `Add` →「By display type」の `RobotModel` を選ぶ | 一覧に `RobotModel` が増える（まだ何も映らない） |
| 3 | `RobotModel` を開き、`Description Topic` を `/robot_description` にする | **ロボットが映る** |
| 4 | もう一度 `Add` で、`TF` を足す | 各 link の座標軸と名前が重なって映る |

`Description Topic` を開くと QoS の設定がある。`robot_state_publisher` は `/robot_description` を
起動時に 1 回だけ、`TRANSIENT_LOCAL`（P07）で配る。だから後から起動した RViz2 にも届く。
実際の設定は `ros2 topic info -v /robot_description` で確かめる。この版の RViz2 は、画面の `Durability Policy` が
`Volatile` でも、`/robot_description` だけは `TRANSIENT_LOCAL` で受け取っていた。

**`Fixed Frame` は「何を動かない基準にして描くか」**である。TF の木にある名前でなければならない。
この演習の木には `map` が無いので、`base_footprint` にする。

ドラッグで回転、ホイールで拡大し、次を確かめる。

- 車輪が立っていて、車体の左右に付いている
- 車輪とキャスタの下の端が、格子（高さ 0）に付いている
- `TF` の軸の色は、**赤が x（前）、緑が y（左）、青が z（上）**。カメラは赤い軸の側に付いている

`RobotModel` の `Visual Enabled` を外し、`Collision Enabled` を付けると、当たり判定の形が映る。
**見た目と同じ形・同じ場所か**を、ここで確かめておく。確かめたら元に戻す。

### 6.2 車輪を回す

`Joint State Publisher` の画面で、`left_wheel_joint` のスライダーを動かす。

**期待される結果（ブラウザ）:** `left_wheel_link` の座標軸が、車輪の軸（緑の y 軸）を中心に回る。
円柱は回しても見た目が変わらないので、**座標軸を見る**。

スライダーの上の `Randomize` で適当な角度に、`Center` で 0 に戻る。

### 6.3 設定を保存する

RViz2 の `File` →「Save Config As」で、次の場所に保存する。

```
/workspace/ros2_ws/src/sim_description/rviz/sim_robot.rviz
```

保存したら RViz2 を閉じ、launch も `Ctrl+C` で止める。launch に、次の条件で RViz2 を足す。

| # | 条件 |
|:-:|---|
| 1 | `rviz2`（パッケージ名も実行ファイル名も同じ）を起動する |
| 2 | 引数 `-d` で、保存した設定を渡す（`Node` の `arguments` に、`-d` とパスを別々の要素で書く） |

`rviz/` のファイルは**いま増えた**ので、ビルドし直してから起動する。

```bash
colcon build --symlink-install --packages-select sim_description
```

```bash
ros2 launch sim_description display.launch.py
```

**期待される結果（ブラウザ）:** 1 つのコマンドで、スライダーの画面と、設定済みの RViz2 が開き、ロボットが映る。

**ビルドが要るのは、ファイルを増やしたときと `setup.py` を直したとき**である。中身を直しただけなら、
`--symlink-install` でつながっているので、launch を起動し直すだけでよい。

### 6.4 木を確かめる

P15 と同じように、git に入らない `log/` の中で実行する（**ターミナル B**）。

```bash
cd log
```

```bash
ros2 run tf2_tools view_frames
```

```bash
cd ..
```

できた `frames_....pdf` を Mac で開く（`ros2_ws/log/` の中にある）。

**期待される結果:** `base_footprint` → `base_link` の下に、車輪 2 つ・`caster_link`・`lidar_link`・`camera_link` が並ぶ。
車輪の 2 本だけ、流れ続ける `/tf` の周期が書いてあり、固定の関節は `10000.0` になる。

---

## Step 7 わざと壊す

壊す前に、動いている xacro を写しておく。

```bash
cp src/sim_description/urdf/sim_robot.urdf.xacro /tmp/good.xacro
```

1 つ試すたびに、次で元に戻す。

```bash
cp /tmp/good.xacro src/sim_description/urdf/sim_robot.urdf.xacro
```

### 7.1 エラーにならない間違い

左の車輪のマクロを使う行から、**`xacro:` だけを消す**（`<xacro:wheel ...>` → `<wheel ...>`）。
何が起きるか予想してから、2.5 の 2 つのコマンドを打つ。

**期待される結果:** xacro も `check_urdf` も**エラーを出さない**。`check_urdf` の一覧から、`left_wheel_link` が消えている。

`xacro:` が無いと、xacro は「自分の命令ではない」と見て、そのまま URDF に書き出す。
URDF を読む側は、知らない要素を黙って飛ばす。**エラーが無いことは、全部入っていることの証拠にならない。**

### 7.2 エラーになる間違い

次の 3 つを 1 つずつ試し、**どちらのコマンドが、何と言って気づくか**を表に書き込む。

| 壊し方 | 気づくのは | メッセージの要点 |
|---|---|---|
| `${...}` の中の変数名を 1 文字変える | | |
| `lidar_joint` の `<child link="..."/>` を、存在しない名前にする | | |
| `lidar_joint` を丸ごと消す | | |

<details>
<summary>答え</summary>

| 壊し方 | 気づくのは | メッセージの要点 |
|---|---|---|
| 変数名の間違い | `xacro` | `error: name '...' is not defined`。その下に、どのマクロの中かも出る |
| 子の名前の間違い | `check_urdf` | `Failed to build tree: child link [...] of joint [lidar_joint] not found` |
| 関節が無い | `check_urdf` | `Failed to find root link: Two root links found: [base_footprint] and [lidar_link]` |

xacro が見るのは「変数と計算」、`check_urdf` が見るのは「ロボットとしてつながっているか」である。
**URDF は、根が 1 つの木でなければならない。** P15 の TF と同じである。

</details>

### 7.3 慣性を忘れる

車輪のマクロから、`<inertial>` を作る行を消す（左右の車輪の両方から無くなる）。

変換して `check_urdf` を打ち、launch を起動して RViz2 を見る。

**期待される結果:** `check_urdf` は成功し、RViz2 でも**何も変わらない**。

次に、**Gazebo に読ませた場合の形**へ変換してみる。Gazebo を起動しなくても、変換だけできる。

```bash
xacro src/sim_description/urdf/sim_robot.urdf.xacro > /tmp/sim_robot.urdf
```

```bash
gz sdf -p /tmp/sim_robot.urdf > /tmp/sim_robot.sdf
```

**期待される結果（主要な行。右の車輪にも同じ警告が出る）:**

```
Warning [parser_urdf.cc:2774] Error Code 19: Msg: urdf2sdf: link[left_wheel_link] has no <inertial> block defined. ...
Warning [parser_urdf.cc:2777] Error Code 19: Msg: urdf2sdf: link[left_wheel_link] is not modeled in sdf.
```

```bash
grep "<link name" /tmp/sim_robot.sdf
```

**期待される結果:** 車輪が無い。**重さの無い link は、Gazebo では存在しないことになる。**

```
    <link name='base_footprint'>
```

元に戻して同じことをすると、警告は出ず、次の 3 つになる。

```
    <link name='base_footprint'>
    <link name='left_wheel_link'>
    <link name='right_wheel_link'>
```

この演習のモデルを、実際に Gazebo の床に置いて比べると、次のようになった。

| モデル | 8 秒後 |
|---|---|
| 正しいもの | 床の上に水平に止まっている |
| 左の車輪だけ `<inertial>` が無い | 車輪が片方無いので、傾いて床に付く |
| `<inertial>` が 1 つも無い | 置けない（`A model must have at least one link.`） |
| `<collision>` が 1 つも無い | **床をすり抜けて落ち続ける** |

`base_link`・`lidar_link` などが無いのは、**正しい動き**である。`fixed` の関節でつながった部品は、
Gazebo では 1 つの塊（`base_footprint`）にまとめられる。重さと当たり判定は、塊の側に足されている。

**P19 へ進む前に、ここで 3 つ出ることを必ず確かめておく。**

終わったら、`/tmp/good.xacro` を戻し、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、RViz2 のロボットの車輪がスライダーで回れば、P16 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `<visual>`・`<collision>`・`<inertial>` は、それぞれ何に使われるか。RViz2 で正しく見えていれば、3 つとも正しいと言えるか。
2. 関節の `<origin>` と、`<visual>` の中の `<origin>` は、どう違うか。TF に出るのはどちらか。
3. `joint_state_publisher_gui` を起動しないと、`lidar_link` の TF はあるのに車輪の TF が無い。なぜか。
4. RViz2 を起動したら、ロボットが真っ白な塊になって映り、`Global Status` がエラーになった。まず何を見るか。
5. 重さ 0.2 kg・半径 0.05 m・幅 0.03 m の車輪の、軸のまわりの慣性はいくつか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `XML parsing error: unbound prefix` | `<robot>` に `xmlns:xacro=...` が無い | 2.2 の 1 行目を書く |
| `XML parsing error: mismatched tag: line ...` | 閉じるタグが無いか、`/>` の `/` が無い | **出た行より上**を探す。閉じ忘れは、後ろのほうで気づかれる |
| `error: name '...' is not defined` | 変数名の綴り | `xacro:property` の `name` と見比べる |
| `error: unknown macro name: xacro:...` | マクロ名の綴り | `xacro:macro` の `name` と見比べる |
| `error: Undefined parameters [...]` | マクロを使う側で、引数を渡していない | 渡す。`Invalid parameter "..."` は逆で、マクロに無い引数を渡している |
| `length [...] is not a valid float` | `${ }` を付けずに変数名を書いた | `"${wheel_width}"` のように囲む |
| `link '...' is not unique.` | 同じ名前の link が 2 つある（左右のマクロに同じ名前を渡したなど） | 名前を分ける |
| 部品が 1 つ足りないのに、エラーが出ない | `xacro:` の付け忘れ | Step 7.1 |
| launch が `file '...' was not found in the share directory` で止まる | `launch/` を `data_files` に登録していないか、登録後にビルドしていない | 1.2 を見直してビルドする |
| launch が `executed command failed. Command: xacro ...` で止まる | その下の `Captured stderr output:` に、本当の理由がある（xacro の書き間違い、または `No such file or directory`） | ファイルが無いなら、`urdf/` の登録とビルド。ほかは 2.5 で確かめる |
| launch が `No such file or directory: 'xacro/...'` で止まる | `'xacro '` の最後の空白が無い | 空白を付ける |
| `Unable to parse the value of parameter robot_description as yaml` | `ParameterValue(..., value_type=str)` で包んでいない | 包む。**包まなくても動くことがある**が、コメントに `寸法: ` のような「`:` と空白」が入った途端に止まる |
| `robot_state_publisher` が `process has died` | URDF として正しくない | その上に出ている `Error:` の行を読む。`check_urdf` と同じ文である |
| RViz2 で車輪だけ映らず、`RobotModel` の `Status` に `No transform from [left_wheel_link] ...` | 車輪の TF が無い | `joint_state_publisher_gui` が動いているかを見る（5.4） |
| 車輪が寝ている / 変な軸で回る | 円柱を回していない / 関節の `<origin>` を回している | 4.2 のヒント 2 |
| RViz2 が開かない・真っ黒 | 画面の仕組みの問題 | [`docs/troubleshooting.md`](../docs/troubleshooting.md) の 7 章 |

---

## 到達確認の答え

1. 見た目、当たり判定、物理計算（重さと回りにくさ）。RViz2 で見ているのはほとんど `<visual>` なので、
   残りの 2 つが正しいとは言えない。`<collision>` は `Collision Enabled` で、`<inertial>` は `gz sdf -p` で確かめる。
2. 関節の `<origin>` は、親から見た子の link の位置で、TF に出る。`<visual>` の `<origin>` は、
   その link の中で形をどこに描くかで、TF には出ない。
3. `lidar_joint` は `fixed` なので、URDF だけで位置が決まる。車輪は `continuous` で、いまの角度が分からないと決まらない。
   角度は `/joint_states` で届くが、それを流すノードがいない。
4. `Fixed Frame`。TF の木に無い名前（既定の `map` など）になっている。
5. 0.2 × 0.05² / 2 = **0.00025**。円柱の式の `izz` である。車輪は寝かせずに立てて使うが、
   `<inertial>` の `<origin>` も一緒に回しているので、式は軸を z としたままでよい。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす `sim_description` をコンテナの一時的なワークスペースで作り、`xacro`・`check_urdf`・`gz sdf -p` の出力、TF の値、launch と書き間違いごとのエラー文を確認済み（xacro 2.1.1、robot_state_publisher 3.3.4、joint_state_publisher_gui 2.4.3、rviz2 14.1.23。モデルは載せない方針のため省略）。RViz2 の表示（正しい場合・`Fixed Frame` が `map` の場合・車輪の TF が無い場合）とスライダーで車輪の座標軸が回ることは、仮想画面の画像で確認した。Step 7.3 の比較は、画面なしの Gazebo（ros_gz_sim 1.0.24）の床に置いて位置と傾きを読んだ。RViz2 の `Add` と「Save Config As」の手作業（設定ファイルは直接書いて確認）、`Collision Enabled` の見え方、ブラウザ（noVNC）での操作、Mac での PDF の表示、PyCharm での操作は未確認 |
