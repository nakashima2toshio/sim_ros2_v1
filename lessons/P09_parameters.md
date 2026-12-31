# P09 パラメータ ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 2 時間 |
| 使うもの | turtlesim、`rclpy`、エディタ（PyCharm）、ブラウザ（noVNC） |
| 作るもの | 動かしたまま速さを変えられる `circle_driver`（P06 のノードを作り変える） |
| 前提 | [P06](P06_pub_sub_timer.md) の `circle_driver` が動くこと |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P09 |
| 対応する公式チュートリアル | Using parameters in a class (Python) ／ Monitoring for parameter changes (Python) |

**目的:** ノードの振る舞いを、**コードを変えずに外から調整できる**ようにする。
P03 では turtlesim のパラメータを変えた。今度は、変えられる側を自分で書く。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4、rclpy 7.1.12）で、
条件を満たすノードを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 いまは変えられない](#step-1-いまは変えられない)
2. [Step 2 パラメータを宣言する](#step-2-パラメータを宣言する)
3. [Step 3 動かしたまま変える](#step-3-動かしたまま変える)
4. [Step 4 わざと「成功したのに変わらない」を起こす](#step-4-わざと成功したのに変わらないを起こす)
5. [Step 5 組み合わせを確かめて断る](#step-5-組み合わせを確かめて断る)
6. [Step 6 ファイルにまとめて渡す](#step-6-ファイルにまとめて渡す)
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
| **ターミナル B** | Mac で `./scripts/sh.sh` | `circle_driver` を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | パラメータを読み書きする |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、すべて `/workspace/ros2_ws` で打つ。

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B** で、P06 の `circle_driver` をそのまま動かす。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py circle_driver
```

> 💡 この演習では速さを何度も変えるので、亀が壁に当たることがある。そのときは **ターミナル C** で
> `ros2 service call /reset std_srvs/srv/Empty` を打ち、最初の位置に戻す。`circle_driver` は止めなくてよい。

---

## Step 1 いまは変えられない

`circle_driver` は、速さをコードに直接書いている。外から変えようとすると、どうなるか。
**ターミナル C** で、持っているパラメータを見る。

```bash
ros2 param list /circle_driver
```

**期待される結果:** どのノードにも付いてくる 2 つだけがある。速さは無い。

```
  start_type_description_service
  use_sim_time
```

無いものを設定してみる。

```bash
ros2 param set /circle_driver linear_speed 1.0
```

**期待される結果（ターミナル C）:**

```
Setting parameter failed: Invalid access to undeclared parameter(s): []
```

**ターミナル B** にも、同じ文の `[WARN]` が 1 行出る。

`undeclared` は「宣言していない」という意味である（`[]` の中に名前は出ない）。
**ノードが「持つ」と宣言したパラメータしか、設定できない。** 打ち間違えた名前が、知らないうちに増えることはない。

確かめたら、**ターミナル B** を `Ctrl+C` で止める。

---

## Step 2 パラメータを宣言する

### 2.1 条件

P06 の **`circle_driver.py`** を、次の条件を満たすように書き換える。

| # | 条件 |
|:-:|---|
| 1 | 下の表の 2 つのパラメータを宣言する。**説明と範囲**も付ける |
| 2 | 指令を送るたびに、**そのときの**パラメータの値を使う |
| 3 | そのほか（ノードの名前・トピック・0.5 秒ごと・`Ctrl+C` での終わり方）は、P06 のままにする |

| パラメータ | 型 | 既定値 | 範囲 | 意味 |
|---|---|:-:|:-:|---|
| `linear_speed` | 小数 | 2.0 | 0.0〜3.0 | 前進の速さ |
| `angular_speed` | 小数 | 1.0 | -3.0〜3.0 | 回る速さ（ラジアン/秒）。マイナスは右回り |

新しく使う型のパッケージ `rcl_interfaces` の `<depend>` を、`package.xml` に書き足す（P06 の Step 1 と同じ）。

### 2.2 使う API

| API | 役割 |
|---|---|
| `declare_parameter(名前, 既定値, 説明書き)` | パラメータを持つと宣言する（`Node` のメソッド）。説明書きは省ける |
| `get_parameter(名前).value` | いまの値を取り出す（`Node` のメソッド） |
| `ParameterDescriptor` | 説明書き。`description` に説明、`floating_point_range` に範囲を入れる |
| `FloatingPointRange` | 小数の範囲。`from_value` が下限、`to_value` が上限 |

`ParameterDescriptor` と `FloatingPointRange` は、`rcl_interfaces.msg` から取り込む。

**型は、既定値から決まる。** `2.0` と書けば小数、`2` と書けば整数のパラメータになり、後から別の型は入れられない。

### 2.3 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：どこに何を足すか</summary>

- 宣言するのは `__init__` の中。親クラスの `__init__` を呼んだ後、送り口やタイマを作る前に置く
- 値を取り出すのは、**タイマから呼ばれるメソッドの中**。P06 で `2.0` と `1.0` を直接書いていたところを置き換える

まず説明書きを付けずに 2 つ宣言して動かし、動いてから説明書きを足すと、間違えた場所が分かりやすい。

</details>

<details>
<summary>ヒント 2：説明書きの作り方</summary>

`ParameterDescriptor(...)` の `( )` の中に、`description=` と `floating_point_range=` を書く。

`floating_point_range` に渡すのは、`FloatingPointRange` **を 1 つ入れたリスト**である。`[ ]` を忘れない。

</details>

<details>
<summary>ヒント 3：中身を確かめる</summary>

どんなフィールドがあるかは、P02 と同じコマンドで調べられる。

```bash
ros2 interface show rcl_interfaces/msg/ParameterDescriptor
```

</details>

---

## Step 3 動かしたまま変える

### 3.1 動かす

`circle_driver` は P06 で登録してある。コードだけの変更なので、ビルドは要らない。**ターミナル B** で動かす。

```bash
ros2 run sim_nodes_py circle_driver
```

**期待される結果（ブラウザ）:** P06 と同じ円を描く。既定値が同じだからである。

### 3.2 宣言した内容を見る

**ターミナル C** で実行する。

```bash
ros2 param list /circle_driver
```

**期待される結果:** Step 1 の 2 つに、`angular_speed` と `linear_speed` が加わる。

```bash
ros2 param describe /circle_driver linear_speed
```

**期待される結果（`Description` は自分で書いたもの）:**

```
Parameter name: linear_speed
  Type: double
  Description: Forward speed
  Constraints:
    Min value: 0.0
    Max value: 3.0
```

付けた説明と範囲は、**コードを読まなくても、使う人が調べられる**。

### 3.3 値を変える

**ブラウザ**を見ながら打つ。

```bash
ros2 param set /circle_driver linear_speed 1.0
```

**期待される結果**

- **ターミナル C:** `Set parameter successful`
- **ブラウザ:** すぐに（遅くとも 0.5 秒後に）ゆっくりになり、円が小さくなる

半径は「前進の速さ ÷ 回る速さ」だった（P06）。1.0 ÷ 1.0 で、半径は 1.0 になる。

> 💡 変わったことは、`/parameter_events` というトピックにも流れる。別のターミナルで
> `ros2 topic echo /parameter_events` を動かしておくと、`changed_parameters` に名前と新しい値が出る。
> ほかのノードがこれを受け取れば、パラメータの変化を見張れる（公式の「Monitoring for parameter changes」）。

続けて、回る向きを変える。

```bash
ros2 param set /circle_driver angular_speed -1.0
```

**期待される結果（ブラウザ）:** 右回りに変わる。

### 3.4 断られる値を入れる

**次の 3 つは、どれも断られる。** 理由の文がどう違うかを見る。

```bash
ros2 param set /circle_driver linear_speed 5.0
```

```bash
ros2 param set /circle_driver linear_speed 1
```

```bash
ros2 param set /circle_driver speed 1.0
```

**期待される結果（上から順に）:**

```
Setting parameter failed: Parameter linear_speed out of range Min: 0.0, Max: 3.0, value: 5.0
Setting parameter failed: Wrong parameter type, expected 'Type.DOUBLE' got 'Type.INTEGER'
Setting parameter failed: Invalid access to undeclared parameter(s): []
```

| 打った値 | 断られた理由 |
|---|---|
| `5.0` | 範囲の外 |
| `1` | 型が違う。**小数のパラメータには `1.0` と書く** |
| `speed` | 宣言していない名前 |

どれも、**自分では確かめるコードを書いていない**。宣言した内容をもとに、rclpy が断っている。

### 3.5 止めると元に戻る

**ターミナル B** を `Ctrl+C` で止めて、もう一度同じコマンドで動かし、値を見る（**ターミナル C**）。

```bash
ros2 param get /circle_driver linear_speed
```

**期待される結果:** 変える前の既定値に戻っている。

```
Double value is: 2.0
```

`ros2 param set` で変えた値は、ノードが動いている間だけ有効である。残す方法は Step 6 で扱う。

---

## Step 4 わざと「成功したのに変わらない」を起こす

**この演習で一番大事な失敗を、自分で起こしておく。**

### 4.1 予想して、書き換える

値を取り出す場所を、タイマから呼ばれるメソッドから **`__init__` に移す**。

- `__init__` で 2 つの値を取り出し、`self.` を付けた変数に入れる
- タイマから呼ばれるメソッドでは、その変数を使う

見た目はすっきりする。**`ros2 param set` で速さを変えると何が起きるか**を予想してから、次へ進む。

### 4.2 動かす

**ターミナル B** を止めて動かし直し、**ターミナル C** で速さを変える。

```bash
ros2 param set /circle_driver linear_speed 1.0
```

```bash
ros2 param get /circle_driver linear_speed
```

**期待される結果（ターミナル C）:** 成功し、値も変わっている。

```
Set parameter successful
Double value is: 1.0
```

**期待される結果（ブラウザ）:** 亀の動きは**何も変わらない**。

**なぜか。** `__init__` が動くのは、起動したときの 1 回だけである。変数に入れたのは、そのときの値の**写し**で、
パラメータが変わっても、写しは古いまま残る。

> **`Set parameter successful` は「値を覚えた」という意味で、「動きが変わった」という意味ではない。**

P07 の Step 5.3 で QoS が変わらなかったのも、同じ形である。

**確かめたら、元に戻す。** Step 3.3 のとおりに動きが変わることを確かめる。

---

## Step 5 組み合わせを確かめて断る

### 5.1 範囲だけでは足りない

**ターミナル B** で `circle_driver` を動かし直し、**ターミナル C** で回る速さを小さくする。

```bash
ros2 param set /circle_driver angular_speed 0.1
```

**期待される結果**

- **ターミナル C:** `Set parameter successful`（範囲の中なので、受け入れられる）
- **ブラウザ:** 亀はほとんど曲がらずに進み、数秒で壁に当たる
- **ターミナル A:** `Oh no! I hit the wall!` の WARN が出続ける

半径は 2.0 ÷ 0.1 で 20 になり、画面（一辺が約 11）に収まらない。
`0.1` という値そのものが悪いのではなく、**前進の速さとの組み合わせ**が悪い。
1 つずつの範囲では、これを断れない。

亀を戻し、値も戻しておく。

```bash
ros2 param set /circle_driver angular_speed 1.0
```

```bash
ros2 service call /reset std_srvs/srv/Empty
```

### 5.2 条件

`circle_driver.py` に、値を確かめる関数を足す。

| # | 条件 |
|:-:|---|
| 1 | 変えた後の**円の半径が 2.5 より大きくなる**変更は断り、理由の文を返す |
| 2 | 回る速さが 0 のときも、落ちずに答える（前進の速さも 0 なら、止まるだけなので受け入れる） |
| 3 | 受け入れたときは、変えた後の 2 つの値を INFO のログに出す |

最初の位置（5.54, 5.54）から左回りに描き始めると、円の上の端は `y = 5.54 + 半径 × 2` になる。
半径が 2.5 なら約 10.5 で、画面に収まる。

### 5.3 使う API

| API | 役割 |
|---|---|
| `add_on_set_parameters_callback(関数)` | パラメータが変わる**直前**に、関数を呼ぶ（`Node` のメソッド） |
| `SetParametersResult(successful=…, reason=…)` | 確かめた結果。`rcl_interfaces.msg` から取り込む |

渡す関数は、`self` のほかに**引数を 1 つ**受け取る。中身は、変えようとしているパラメータの**リスト**である。
1 つずつ取り出すと、`.name` で名前、`.value` で新しい値が分かる。

確かめる順番は、次のようになっている。

```mermaid
flowchart TB
    S["ros2 param set"] --> D{"宣言してあるか"}
    D -->|"はい"| T{"型は合うか"}
    T -->|"はい"| R{"範囲の中か"}
    R -->|"はい"| C{"自分で書いた関数"}
    C -->|"successful=True"| OK["値を覚える"]
    D -->|"いいえ"| NG["断る（値はそのまま）"]
    T -->|"いいえ"| NG
    R -->|"いいえ"| NG
    C -->|"successful=False"| NG
classDef default fill:#000,stroke:#fff,color:#fff
class S,D,T,R,C,OK,NG default
```

上の 3 つは rclpy がしてくれる。自分で書くのは、**最後の 1 つだけ**である。

### 5.4 ヒント

<details>
<summary>ヒント 1：この関数の仕事</summary>

**合格か不合格かを答えるだけ**である。値を覚えるのは、合格の後に rclpy がする。

そのため、この関数の中で `get_parameter` を使うと、返ってくるのは**変わる前**の値である。

</details>

<details>
<summary>ヒント 2：変えた後の 2 つの値を揃える</summary>

`ros2 param set` で届くのは 1 つだけなのに、半径の計算には 2 つ要る。

1. いまの値を 2 つとも `get_parameter` で取り出し、変数に入れる
2. 届いたリストを `for` で見て、名前が合うほうの変数を**新しい値で上書きする**
3. 揃った 2 つで確かめる

</details>

<details>
<summary>ヒント 3：回る速さが 0 のとき</summary>

「前進 ÷ 回転」を計算すると、0 で割ることになって落ちる。
両辺に回る速さを掛ければ、割り算をせずに「前進の速さが、2.5 × 回る速さより大きいか」で比べられる。

回る速さはマイナスにもなるので、`abs()` で符号を取ってから比べる。

</details>

<details>
<summary>ヒント 4：関数を渡す場所</summary>

`__init__` で、2 つのパラメータを**宣言した後**に `add_on_set_parameters_callback` を呼ぶ。
宣言するときにもこの関数は呼ばれるので、先に渡すと、まだ宣言していないほうを読もうとして落ちる。

タイマと同じく、渡すのは関数そのもので、名前の後ろに `()` を付けない。

</details>

### 5.5 確かめる

**ターミナル B** で `circle_driver` を動かし直す（値は既定の 2.0 と 1.0 に戻る）。
**ターミナル C** で、前進の速さを上げる。

```bash
ros2 param set /circle_driver linear_speed 3.0
```

**期待される結果（コロンの後ろは自分で書いた理由の文）:** 3.0 ÷ 1.0 で半径が 3.0 になるので、断られる。

```
Setting parameter failed: radius must be 2.5 or less
```

**同じ 3.0 を、受け入れさせるにはどうすればよいか。** 考えてから、次を打つ。

```bash
ros2 param set /circle_driver angular_speed 1.5
```

```bash
ros2 param set /circle_driver linear_speed 3.0
```

**期待される結果**

- **ターミナル C:** 2 つとも `Set parameter successful`
- **ターミナル B（文言は自分で書いたもの）:** 受け入れるたびに 1 行ずつ出る

  ```
  [INFO] [...] [circle_driver]: accepted: linear=2.0 angular=1.5
  [INFO] [...] [circle_driver]: accepted: linear=3.0 angular=1.5
  ```

- **ブラウザ:** 最初と同じ大きさの円を、速く描く（3.0 ÷ 1.5 で、半径は 2.0）

**1 つずつ変えるときは、順番で結果が変わる。** 途中の組み合わせも確かめられるからである。

最後に、0 を試す。

```bash
ros2 param set /circle_driver angular_speed 0.0
```

**期待される結果:** 断られる。**ターミナル B** の `circle_driver` が動き続けていることも確かめる。

---

## Step 6 ファイルにまとめて渡す

### 6.1 いまの値を保存する

気に入った値は、P03 と同じ方法で残せる。今度は、自分のパッケージの中に置く。**ターミナル C** で実行する。

```bash
mkdir -p src/sim_nodes_py/config
```

```bash
ros2 param dump /circle_driver > src/sim_nodes_py/config/circle_driver.yaml
```

エディタで開くと、次の形になっている。

```yaml
/circle_driver:
  ros__parameters:
    angular_speed: 1.5
    linear_speed: 3.0
    start_type_description_service: true
    use_sim_time: false
```

| 行 | 意味 |
|---|---|
| `/circle_driver:` | どのノードに渡すか。**ノードの名前**であり、ファイル名や登録名ではない |
| `ros__parameters:` | 決まり文句。`_` は `ros` の後ろに **2 つ**ある |
| その下 | パラメータの名前と値 |

下の 2 行（`start_type_description_service` と `use_sim_time`）は、消してもよい。

### 6.2 ファイルを渡して起動する

**ターミナル B** を止め、次のように動かす。

```bash
ros2 run sim_nodes_py circle_driver --ros-args --params-file src/sim_nodes_py/config/circle_driver.yaml
```

**期待される結果（ブラウザ）:** はじめから、Step 5 の最後と同じ速い円を描く。

1 つだけ変えたいときは、後ろに `-p` を足す。

```bash
ros2 run sim_nodes_py circle_driver --ros-args --params-file src/sim_nodes_py/config/circle_driver.yaml -p linear_speed:=1.0
```

**期待される結果:** `ros2 param get /circle_driver linear_speed` が `1.0`、`angular_speed` は `1.5`（ファイルの値）になる。

### 6.3 わざと間違える

ファイルを書き換えて、起動してみる。**どちらのほうが困るか**を考えながら試す。1 つ試すたびに元に戻す。

| 書き換え | 起動すると |
|---|---|
| `linear_speed: 3.0` を `3` にする | すぐに落ちる。最後のほうに `Trying to set parameter 'linear_speed' to '3' of type 'INTEGER', expecting type 'DOUBLE'` と出る |
| `linear_speed: 3.0` を `9.0` にする | すぐに落ちる。`out of range Min: 0.0, Max: 3.0, value: 9.0` と出る |
| 1 行目の `/circle_driver:` を `/circle:` にする | **何も出ずに、既定値（2.0 と 1.0）で動く** |
| `linear_speed` を `linear_sped` にする | **何も出ずに、そのパラメータだけ既定値で動く** |

**名前の間違いは、誰も教えてくれない。** 値の間違いは落ちるので気づけるが、名前の間違いは黙って動く。

> 💡 起動した後に `ros2 param get` で値を見るか、P07 の `qos_publisher` のように、
> 起動時に値をログに出しておくと気づける。

### 6.4 起動するときは確かめていない

もう 1 つ、見落としやすい点がある。Step 5.5 で断られた組み合わせを、**起動するときに**渡してみる。

```bash
ros2 run sim_nodes_py circle_driver --ros-args -p angular_speed:=0.1
```

**期待される結果（ブラウザ）:** 断られずに起動し、亀は壁へ向かう。

Step 5 の関数は、**渡した後の変更**だけを確かめる。宣言したとき（起動時の値が入るとき）には、まだ渡していない。
一方、範囲は宣言と一緒に決まるので、6.3 のとおり起動時にも効く。

余力があれば、宣言の後に自分で一度確かめ、悪い組み合わせなら WARN を出すようにしてみる。

終わったら、**ターミナル A と B** を `Ctrl+C` で止める。

---

## 到達確認

次の 5 問に答えられ、`ros2 param set` で亀の動きがすぐに変わり、範囲の外の値が断られれば、P09 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `ros2 param set /circle_driver linear_speed 2` が断られた。なぜか。どう打てばよいか。
2. `Set parameter successful` と出たのに、動きが変わらない。最初に疑うのはどこか。
3. 「範囲」で断れるものと、`add_on_set_parameters_callback` でなければ断れないものは、何が違うか。
4. 確かめる関数の中で `self.get_parameter('linear_speed').value` を読むと、変わる前と後のどちらの値か。
5. YAML ファイルを渡したのに、既定値のまま動いている。エラーは出ていない。何を確かめるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Invalid access to undeclared parameter(s): linear_speed` で落ちる | 宣言する前に読んでいるか、宣言した名前と読む名前が違う | 宣言を先にし、名前の綴りを揃える |
| 同じエラーで、宣言の行から落ちている | 宣言より先に `add_on_set_parameters_callback` を呼んでいる | 2 つとも宣言した後に呼ぶ |
| `'FloatingPointRange' object is not subscriptable` | 範囲をリストに入れていない | `[ ]` で囲む |
| 起動してすぐ、``Assertion `PyFloat_Check(field)' failed.`` で落ちる | 既定値を `2` と書き、整数のパラメータになっている | `2.0` に直す |
| `Set parameter successful` と出るのに、動きが変わらない | 起動したときに読んだ値を使い続けている | 送るたびに読む（Step 4） |
| すべての変更が `Callback returned an invalid type` で断られる | 確かめる関数の最後に `return` が無い | `SetParametersResult(successful=True)` を返す |
| 悪い値が通り、次に入れた正しい値が断られる | 変わる前の値で確かめている | 届いたリストの新しい値で上書きしてから確かめる（ヒント 2） |
| `ros2 param set` が返ってこない | 確かめる関数の中で落ちた（`ZeroDivisionError` など） | **ターミナル B** のエラーを見る |
| `Node not found` | ノードが動いていないか、名前が違う | `ros2 node list` で確かめる |
| `Couldn't parse params file` で落ちる | ファイルが無いか、`ros__parameters:` の行が無い | 続きの文を見る。`Error opening YAML file` ならパス、`Cannot have a value before ros__parameters` なら中身を直す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `linear_speed` は小数で宣言してあり、`2` は整数だから。`2.0` と打つ。
2. 値を読んでいる場所。`__init__` で一度だけ読んで変数に入れていると、パラメータが変わっても写しは変わらない。
3. 範囲で断れるのは、**1 つの値だけを見て**良し悪しが決まるもの。半径のように、
   ほかのパラメータとの組み合わせで決まるものは、関数で確かめる。
4. 変わる前の値。関数が合格と答えた後に、rclpy が新しい値を覚える。新しい値は、引数のリストから取り出す。
5. 名前を確かめる。1 行目のノードの名前と、パラメータの名前の綴りである。
   `ros2 param dump` の出力と見比べると、違いを見つけやすい。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。P06 のままのノード・宣言だけのノード・条件を満たすノードと、失敗例のノードをコンテナの一時的なワークスペースで動かし、`ros2 param` の出力・断られるときの文・起動時のエラー文・パラメータファイルの間違い方ごとの動きを確認済み（turtlesim 1.8.4、rclpy 7.1.12、ros2param 0.32.12。コードは載せない方針のため省略）。亀の動きは画面ではなく、`/turtle1/cmd_vel` と `/turtle1/pose` の値、turtlesim のログで確認したため、ブラウザの見え方と、PyCharm での操作は未確認。6.4 の発展課題（起動時に自分で確かめる）は動かしていない |
