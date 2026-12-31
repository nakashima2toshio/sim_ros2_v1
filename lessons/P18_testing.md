# P18 テスト ★3

| 項目 | 内容 |
|---|---|
| ステージ | S3 実用構成 |
| 難易度 / 目安 | ★3 / 4 時間 |
| 使うもの | `pytest`、`colcon test`、`launch_testing`、これまでに作ったノードと launch |
| 作るもの | 計算だけを集めた `turtle_math.py`、その単体テスト、P14 の launch を起動して確かめるテスト |
| 前提 | [P09](P09_parameters.md) の `circle_driver`、[P10](P10_custom_interfaces.md) の `pose_logger`、[P14](P14_launch.md) の `turtles.launch.py`、[P15](P15_tf2.md) の `turtle_follower` が動くこと |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P18 |
| 対応する公式チュートリアル | Testing（CLI / Python / `launch_testing`）、Ament Lint CLI Utilities |

**目的:** ノードのロジックと、ノード群としての動作を、テストで保証できるようになる。
これまでは、動かして亀の動きを目で見て確かめてきた。それを、**コマンド 1 つで何度でも確かめられる形**にする。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトのコンテナ（pytest 7.4.4、launch_testing 3.4.11）で、
条件を満たすノードとテストを動かして確かめた。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：ターミナルを揃える](#0-準備ターミナルを揃える)
1. [Step 1 最初から付いているテストを動かす](#step-1-最初から付いているテストを動かす)
2. [Step 2 計算をノードから切り出す](#step-2-計算をノードから切り出す)
3. [Step 3 単体テストを書く](#step-3-単体テストを書く)
4. [Step 4 わざとロジックを壊す](#step-4-わざとロジックを壊す)
5. [Step 5 launch を起動して確かめるテストを書く](#step-5-launch-を起動して確かめるテストを書く)
6. [Step 6 わざと嘘の合格を起こす](#step-6-わざと嘘の合格を起こす)
7. [余力があれば：終わり方も確かめる](#余力があれば終わり方も確かめる)
8. [到達確認](#到達確認)
9. [うまくいかないとき](#うまくいかないとき)
10. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：ターミナルを揃える

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードとテストを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | ビルドとテスト |
| **ターミナル B** | Mac で `./scripts/sh.sh` | Step 6 で launch を動かす |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

コンテナの中のコマンドは、断りがなければ `/workspace/ros2_ws` で打つ。
**ターミナル A** で、これまでのパッケージをビルドして読み込む。

```bash
colcon build --symlink-install
```

```bash
source install/setup.bash
```

> ⚠️ **turtlesim や自分のノードが動いていたら、すべて止めておく。** 理由は Step 6 で確かめる。
> `ros2 node list` に何も出なければよい。

---

## Step 1 最初から付いているテストを動かす

### 1.1 動かす

P05 で `ros2 pkg create` を使ったとき、`test/` に 3 つのファイルができていた。**ターミナル A** で動かす。

```bash
colcon test --packages-select sim_nodes_py
```

`colcon test` が出すのは、パッケージごとの結果だけである。中身は、次のコマンドで見る。

```bash
colcon test-result --verbose
```

**期待される結果（作ったばかりのパッケージの場合）:**

```
Summary: 3 tests, 0 errors, 0 failures, 1 skipped
```

自分で書いたノードが入っていれば、たいてい `failures` が 1 か 2 になる。**いまは失敗していてよい。**

| ファイル | 調べること | 作ったばかりの状態 |
|---|---|---|
| `test_flake8.py` | Python の書き方（空白・行の長さ・import の順・引用符） | 合格 |
| `test_pep257.py` | 説明文（`"""…"""`）の書き方 | 合格 |
| `test_copyright.py` | ファイルの先頭に著作権の表示があるか | **飛ばされる**（`skipped`） |

どれも動きではなく、**書き方の検査**（lint）である。

### 1.2 読んで直す

`colcon` を通さなくても、同じ検査を直接動かせる。直しては試す間は、こちらのほうが早い。

```bash
ament_flake8 src/sim_nodes_py
```

```bash
ament_pep257 src/sim_nodes_py
```

`ファイル名:行:列: 番号 説明` の形で 1 件ずつ出る。よく出るものは次のとおり。

| 番号 | 意味 | 直し方 |
|---|---|---|
| `Q000` | `"` で囲んでいる | `'` にする |
| `I100` / `I201` | import の順が違う / グループの間に空行が無い | 標準ライブラリを先、その下に 1 行空けて残りを**アルファベット順**に並べる |
| `F401` | import したのに使っていない | 消す |
| `E301` / `E302` | 関数の前の空行が 1 行 / 2 行に足りない | 空行を足す |
| `E501` | 1 行が 99 文字を超えている | 途中で改行する |
| `W291` / `W391` | 行の終わりに空白がある / ファイルの終わりに空行がある | 消す |
| `D400` / `D415` | 説明文の 1 行目が `.` で終わっていない | 下の⚠️ |

> ⚠️ **日本語の説明文でも、終わりは半角の `.` でないと通らない。** `"""速さを送る。"""` は `D400` になり、
> `"""速さを送る."""` は通る。説明文を付けないこと自体は、違反にならない。`#` で始まるコメントは対象外である。

**`failures` が 0 になるまで直す。** 書き方の違反が残っていると、この後の本当の失敗が埋もれてしまう。

<details>
<summary>著作権の検査を使いたいとき</summary>

`test_copyright.py` が飛ばされるのは、`@pytest.mark.skip` の行が付いているからである。
この行を消すと、表示の無いファイルごとに `could not find copyright notice` と出て失敗するようになる。
表示は、次のコマンドで自動で書き足せる。

```bash
ament_copyright --add-missing "Your Name" apache2 src/sim_nodes_py
```

**公開するファイルに名前が入る**ので、入れたくなければ飛ばしたままにする。この演習では飛ばしたままでよい。

</details>

---

## Step 2 計算をノードから切り出す

### 2.1 なぜ切り出すのか

たとえば「半径が 2.5 を超えたら断る」（P09）を確かめるには、ノードを起動し、`ros2 param set` を打ち、返事を読む必要があった。
条件を 10 通り試すなら、これを 10 回くり返すことになる。

**判断や計算の部分だけを、ただの関数にする。** 関数なら、値を渡して返り値を見るだけで済む。

```mermaid
flowchart LR
    subgraph N["ノード（ROS 2 が要る）"]
        A["受け取る"] --> C["送る・答える"]
    end
    subgraph M["turtle_math.py（ROS 2 が要らない）"]
        F["計算・判断"]
    end
    A -->|"数を渡す"| F
    F -->|"結果を返す"| C
    T["単体テスト"] -->|"同じ関数を直接呼ぶ"| F
classDef default fill:#000,stroke:#fff,color:#fff
class A,C,F,T default
style N fill:#1a1a1a,stroke:#fff,color:#fff
style M fill:#1a1a1a,stroke:#fff,color:#fff
```

### 2.2 条件

内側の `sim_nodes_py/` に **`turtle_math.py`** を作り、次の 3 つの関数を置く。

| 関数 | 返すもの | 元のノード |
|---|---|---|
| `is_near_wall(x, y)` | `x` か `y` が 1.0 より小さい、または 10.0 より大きいとき `True`。それ以外は `False` | P06・P10 の `pose_logger` |
| `is_circle_ok(linear, angular)` | 円の半径が 2.5 以下のとき `True`。`angular` が 0 のときは、`linear` も 0 なら `True`、そうでなければ `False` | P09 の `circle_driver` |
| `follow_command(x, y)` | 自分から見た相手の位置から決めた、前進と回転の速さの組 `(linear, angular)` | P15 の `turtle_follower` |

| # | 条件 |
|:-:|---|
| 1 | `turtle_math.py` は **`rclpy` もメッセージ型も import しない**（使ってよいのは標準ライブラリだけ） |
| 2 | 3 つの関数は、ログを出さず、何も覚えず、**同じ引数なら必ず同じ値を返す** |
| 3 | 元の 3 つのノードは、自分で計算するのをやめて、この関数を呼ぶ |
| 4 | ノードの動きは変えない |

<details>
<summary>ヒント 1：何を渡して、何を返すか</summary>

ノードの中の計算が `self` やメッセージを使っていたら、そこから**数だけを取り出して**引数にする。

メッセージ（`Twist` など）を作って返すと条件 1 を破る。数だけを返し、`Twist` に入れるのはノードの仕事にする。
値を 2 つ返すには、`return` の後ろに `,` で並べて書く。受け取る側も `,` で並べた 2 つの変数で受け取れる。

</details>

<details>
<summary>ヒント 2：ノードからの呼び出し方</summary>

`from パッケージ名.ファイル名 import 関数名` で取り込む。同じパッケージの中でも、**パッケージ名から書く**。
ファイル名だけの `import turtle_math` では、`ros2 run` で動かしたときに見つからない。

</details>

### 2.3 動きが変わっていないことを確かめる

`turtle_math.py` は実行するものではないので、`setup.py` への登録は要らない。`--symlink-install` でビルドしてあれば、ビルドも要らない。

P14 の launch を動かし、これまでどおり 2 匹が円を描くことを確かめる。

```bash
ros2 launch sim_bringup turtles.launch.py
```

確かめたら **`Ctrl+C` で止める。**

---

## Step 3 単体テストを書く

### 3.1 pytest の決まり

| 決まり | 内容 |
|---|---|
| ファイル名 | `test_` で始める |
| 関数名 | `test_` で始める |
| 確かめ方 | `assert 式` と書く。式が `False` なら、そのテストは失敗になる |

### 3.2 条件

`src/sim_nodes_py/test/` に **`test_turtle_math.py`** を作る。**期待する値は、コードを見ずに条件の表から決める。**
コードを見て書き写すと、間違ったコードを「正しい」とするテストになる。

| 関数 | 確かめること |
|---|---|
| `is_near_wall` | 真ん中（5.5, 5.5）は `False`。左・右・下・上のそれぞれで、壁に近ければ `True` |
| | **境目**：ちょうど 1.0 と 10.0 は `False` |
| `is_circle_ok` | 半径がちょうど 2.5 なら `True`、3.0 なら `False` |
| | `angular` が**マイナス**でも、半径の大きさで決まる |
| | `angular` が 0 のとき、落ちずに答える（2 通り） |
| `follow_command` | 相手が正面（2.0, 0.0）なら、前へ進み、回らない |
| | 相手が左前なら左へ（プラス）、右前なら右へ（マイナス）回る |
| | 相手と同じ場所（0.0, 0.0）なら、どちらも 0 |

<details>
<summary>ヒント 1：最初の 1 つ</summary>

取り込んで、呼んで、比べる。この 3 つだけである。1 つ書けたら、先に 3.3 で動かしてみる。

</details>

<details>
<summary>ヒント 2：同じ形をくり返さない</summary>

値だけが違うテストが並ぶときは、`@pytest.mark.parametrize` を使う。
1 つ目の引数に**引数の名前を並べた文字列**、2 つ目に**値の組のリスト**を渡し、関数の前の行に付ける。
組の数だけ、別々のテストとして数えられる。

</details>

<details>
<summary>ヒント 3：小数を比べる</summary>

計算した小数は、ごくわずかにずれることがある。`==` で直接比べず、`pytest.approx(期待する値)` と比べる。
向きだけを確かめたいときは、`> 0.0` のように書けばよい。**係数を後で調整しても壊れないテスト**になる。

</details>

### 3.3 pytest で直接動かす

**パッケージのフォルダに移って**実行する。

```bash
cd /workspace/ros2_ws/src/sim_nodes_py
```

```bash
python3 -m pytest test/test_turtle_math.py
```

**期待される結果（件数は、書いたテストの数で変わる）:** 1 秒もかからずに終わる。

```
test/test_turtle_math.py ..........                                      [100%]

============================== 10 passed in 0.01s ==============================
```

`.` が 1 つで、合格したテスト 1 つを表す。`F` なら失敗である。

> 💡 この 1 秒足らずが、切り出したことの成果である。turtlesim も、ほかのノードも、画面も使っていない。

### 3.4 colcon test で動かす

`ros2_ws` に戻って、もう一度 `colcon` から動かす。

```bash
cd /workspace/ros2_ws
```

```bash
colcon test --packages-select sim_nodes_py
```

```bash
colcon test-result --verbose
```

**期待される結果:** 件数が、Step 1 の 3 件から、書いた分だけ増えている。登録は何もしていない。
`test/` に置いた `test_*.py` は、自動で見つけてもらえる。

| | `python3 -m pytest` | `colcon test` |
|---|---|---|
| 動かす場所 | パッケージのフォルダ | `ros2_ws` |
| 動くもの | 指定したファイルだけでもよい | パッケージの `test/` 全部（lint も） |
| 失敗の理由 | その場に出る | `colcon test-result --verbose` で見る |
| 前もってのビルド | `turtle_math.py` のような純粋な計算だけなら要らない | 要る（1 度もビルドしていないと断られる） |
| 向いている場面 | **書いている最中** | **コミットする前の、全体の確認** |

---

## Step 4 わざとロジックを壊す

合格するだけでは、テストが役に立つかは分からない。**壊したときに失敗して、初めて信用できる。**

### 4.1 壊す

`turtle_math.py` の `follow_command` で、`atan2` に渡す 2 つの引数を**入れ替える**。実際によくやる間違いである。

```bash
colcon test --packages-select sim_nodes_py
```

続けて、すぐに次を打つ（`$?` は、直前のコマンドの終了コードを表す）。

```bash
echo $?
```

**期待される結果:** 失敗しているのに、終了コードは **`0`（成功）** である。

```
Starting >>> sim_nodes_py
Finished <<< sim_nodes_py [0.46s]	[ with test failures ]

Summary: 1 package finished [0.55s]
  1 package had test failures: sim_nodes_py
0
```

⚠️ `Finished` と `1 package finished` だけを見ると、成功に見える。**見るのは `with test failures` の文字である。**

### 4.2 理由を読む

```bash
colcon test-result --verbose
```

**期待される結果:** どのテストが、どう違ったかが出る。このコマンドの終了コードは `1` になる。

```
build/sim_nodes_py/pytest.xml: 13 tests, 0 errors, 1 failure, 1 skipped
- sim_nodes_py.test.test_turtle_math test_follow
  <<< failure message
    assert 1.5707963267948966 == 0.0 ± 1.0e-12
      comparison failed
      Obtained: 1.5707963267948966
      Expected: 0.0 ± 1.0e-12
  >>>
```

| 語 | 意味 |
|---|---|
| `failure` | テストは動いたが、`assert` が外れた |
| `error` | **テストを始められなかった**（import に失敗したなど） |
| `skipped` | 飛ばした |

正面の相手に対して、1.57 ラジアン（90 度）回れと答えている。引数を入れ替えた結果である。

> 💡 終了コードで失敗を知りたいときは、`colcon test` に `--return-code-on-test-failure` を付ける（失敗すると `1` になる）。
> 自動で実行するときに役に立つ。

### 4.3 始められない失敗

元に戻してから、今度は `turtle_math.py` の `follow_command` という**名前**を `follow_cmd` に変えて、`colcon test` を動かす。

**期待される結果:** `Finished` ではなく **`Failed   <<< sim_nodes_py [..., exited with code 2]`** と出て、終了コードも `2` になる。
`colcon test-result --verbose` には、`1 test, 1 error` と `collection failure` しか出ない。

1 つ import できないだけで、**ほかのテストも、lint も、まったく動いていない。** 理由は pytest を直接動かして読む。

```bash
cd /workspace/ros2_ws/src/sim_nodes_py && python3 -m pytest test/test_turtle_math.py; cd /workspace/ros2_ws
```

**期待される結果:** `ImportError: cannot import name 'follow_command' from 'sim_nodes_py.turtle_math'`

**名前を元に戻し、全部合格することを確かめる。** `colcon test-result` は**最後に動かしたテストの結果**を読むだけなので、
直した後は `colcon test` からやり直す。

---

## Step 5 launch を起動して確かめるテストを書く

### 5.1 単体テストでは見つからないもの

関数が全部正しくても、トピックの名前を 1 文字間違えれば亀は動かない。
**ノードを本当に起動し、トピックが流れることを確かめるテスト**が要る。これを結合テストと呼ぶ。

```mermaid
%%{ init: { "theme": "base", "themeVariables": {
  "background": "#000000", "mainBkg": "#000000",
  "textColor": "#ffffff", "lineColor": "#ffffff",
  "actorBkg": "#000000", "actorTextColor": "#ffffff",
  "actorLineColor": "#ffffff", "noteBkgColor": "#000000",
  "noteTextColor": "#ffffff", "noteBorderColor": "#ffffff" } } }%%
sequenceDiagram
    participant P as pytest
    participant L as launch
    participant N as turtlesim と自作ノード
    P->>L: generate_test_description を呼ぶ
    L->>N: turtles.launch.py を起動
    L->>P: ReadyToTest（始めてよい）
    P->>N: トピックを購読して待つ
    N-->>P: メッセージが届く
    P->>L: 終わったので止める
    L->>N: 全部止める
```

起動と停止は `launch_testing` がする。自分で書くのは、**何を起動するか**と**何を待つか**である。

### 5.2 条件

`src/sim_bringup/test/` に **`test_turtles_launch.py`** を作る。

| # | 条件 |
|:-:|---|
| 1 | P14 の `turtles.launch.py` を、**書き写さずに取り込んで**起動する（引数は既定のまま、亀は 2 匹） |
| 2 | 4 つのトピック `/turtle1/cmd_vel`・`/turtle2/cmd_vel`・`/turtle1/status`・`/turtle2/status` に、1 つ以上届くことを確かめる |
| 3 | 待つ時間には**期限**（15 秒）を付け、届いたらすぐに先へ進む。`time.sleep()` で決まった時間を待たない |
| 4 | 届かなかったときは、**どのトピックが届かなかったか**が失敗の文に出るようにする |

`status` は `pose_logger` が `pose` を受け取って初めて送る。`status` が届けば、turtlesim も動いていることになる。

| 使うもの | 役割 |
|---|---|
| `@pytest.mark.launch_test` | 「launch を起動するテスト」の印。関数の前の行に付ける |
| `generate_test_description()` | 起動するものを `LaunchDescription` で返す関数。**名前は決まっている** |
| `launch_testing.actions.ReadyToTest()` | `LaunchDescription` に入れる「ここから確かめてよい」の合図 |
| `launch_testing.markers.keep_alive` | 合図を最後に置いても、確かめている間は launch を終わらせない印 |
| `IncludeLaunchDescription` / `PythonLaunchDescriptionSource` | 別の launch を取り込む（P14） |
| `unittest.TestCase` | 確かめる側の入れ物。`test_` で始まるメソッドを書く |
| `launch_testing_ros.WaitForTopics(組のリスト, timeout=秒)` | 複数のトピックに届くのを、期限つきで待つ。組は `(トピック名, 型)` |

`WaitForTopics` のメソッドは次の 3 つを使う。

| メソッド | 役割 |
|---|---|
| `wait()` | 待つ。全部届いたら `True`、期限が来たら `False` |
| `topics_not_received()` | 届かなかったトピックの集合 |
| `shutdown()` | 片付ける。**失敗したときも呼ぶ** |

新しく使うパッケージを、`sim_bringup` の `package.xml` に **`<test_depend>`** で足す。
テストのときだけ使うものは、`<depend>` ではなくこちらに書く。

- `launch_testing`・`launch_testing_ros`
- `geometry_msgs`・`sim_interfaces`（待つトピックの型）

### 5.3 ヒント

<details>
<summary>ヒント 1：全体の形</summary>

ファイルは 2 つの部分になる。

1. **起動する側**：印を 2 つ付けた `generate_test_description()`。中身は P14 で書いた `generate_launch_description()` とほとんど同じで、
   取り込む launch と `ReadyToTest()` の 2 つを並べる
2. **確かめる側**：`unittest.TestCase` を継承したクラスと、そのメソッド 1 つ

`setup.py` への登録も `CMakeLists.txt` も要らない。`test/` に置けば、`colcon test` が見つける。

</details>

<details>
<summary>ヒント 2：launch ファイルの場所</summary>

`get_package_share_directory('sim_bringup')`（`ament_index_python.packages`）が、`install/` の中の場所を返す。
テストが使うのは**インストールされた launch** なので、launch を新しく足したときは、先にビルドする。

</details>

<details>
<summary>ヒント 3：失敗しても片付ける</summary>

`WaitForTopics` を作った後を `try` で囲み、`finally` で `shutdown()` を呼ぶ。P06 の `main` と同じ形である。

`self.assertTrue(式, 失敗したときに出すもの)` の 2 つ目に、`topics_not_received()` を渡すと条件 4 を満たせる。

</details>

<details>
<summary>ヒント 4：お手本を読む</summary>

```bash
cat /opt/ros/jazzy/share/launch_testing_ros/examples/wait_for_topic_launch_test.py
```

お手本はノードを直接並べているが、今回は launch を 1 つ取り込むだけなので、もっと短くなる。

</details>

### 5.4 動かす

まず直接動かす。launch を取り込むので、`ros2_ws` で `source install/setup.bash` をしたターミナルで打つ。

```bash
python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** 数秒以内に `1 passed` と出る。亀のウィンドウは、開いてもすぐに閉じる。

15 秒の期限を付けたが、15 秒は待たない。**届いた時点で終わる**からである。

次に、2 つのパッケージをまとめて動かす。

```bash
colcon test --packages-select sim_nodes_py sim_bringup
```

```bash
colcon test-result --verbose
```

**期待される結果（件数は書いたテストの数で変わる）:**

```
Summary: 17 tests, 0 errors, 0 failures, 2 skipped
```

`sim_bringup` の lint で失敗したら、Step 1.2 と同じように直す。launch ファイルは 1 行が長くなりやすい（`E501`）。

> 💡 `colcon test` の途中に `--- stderr: sim_bringup` と `use of fork() may lead to deadlocks` という警告が出ることがある。
> 失敗ではない。

### 5.5 画面が無くても動かす

turtlesim はウィンドウを開くので、画面の無い環境では落ちる。画面の設定を外して試す。

```bash
env -u DISPLAY python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** 約 16 秒かかって失敗する。出力の中に次の行がある。

```
[turtlesim_node-1] qt.qpa.xcb: could not connect to display
AssertionError: False is not true : {'/turtle1/status', '/turtle2/status'}
```

`cmd_vel` は届いている。turtlesim が落ちても `circle_driver` は動くからである。**届かなかったものの一覧が、原因の場所を教えている。**

turtlesim に「画面に描かずに動け」と伝えると、画面が無くても合格する。

```bash
env -u DISPLAY QT_QPA_PLATFORM=offscreen python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** `1 passed`。ウィンドウも開かないので、いつもこの形で動かしてもよい。

---

## Step 6 わざと嘘の合格を起こす

**壊れているのに合格する。** 結合テストで一番怖い失敗を、自分で起こしておく。

### 6.1 壊して、失敗を確かめる

`turtles.launch.py` の `num_turtles` の既定値を、`2` から **`1`** に変える。**ターミナル A** でテストを動かす。

```bash
python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** 正しく失敗する。

```
AssertionError: False is not true : {'/turtle2/status', '/turtle2/cmd_vel'}
```

### 6.2 別のターミナルで亀を動かしておく

**ターミナル B** で、2 匹の亀を動かす。

```bash
source install/setup.bash
```

```bash
ros2 launch sim_bringup turtles.launch.py num_turtles:=2
```

launch は壊したままである。**結果を予想してから**、**ターミナル A** で、さっきと同じテストを動かす。

```bash
python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** **`1 passed`。** 壊れているのに合格する。

テストが受け取ったのは、自分が起動したノードのメッセージではなく、**ターミナル B のノードのメッセージ**である。
同じ `ROS_DOMAIN_ID` にいるので、区別が付かない。

### 6.3 部屋を分ける

ノードは、`ROS_DOMAIN_ID` が同じ相手としか話せない。このコンテナの値は 42 なので、テストだけ別の番号にする。

```bash
ROS_DOMAIN_ID=43 python3 -m pytest src/sim_bringup/test/test_turtles_launch.py
```

**期待される結果:** ターミナル B が動いたままでも、6.1 と同じように**正しく失敗する**。

コマンドの前に付けた値は、そのコマンドと、そこから起動したノードだけに効く。`colcon test` の前にも同じように付けられる。

> **結合テストは、いつも別の `ROS_DOMAIN_ID` で動かす。** 前のテストの止め忘れにも、だまされなくなる。

**ターミナル B** を `Ctrl+C` で止め、**`num_turtles` の既定値を `2` に戻す。** 最後に、全部を通す。

```bash
ROS_DOMAIN_ID=43 colcon test --packages-select sim_nodes_py sim_bringup
```

```bash
colcon test-result --verbose
```

**期待される結果:** `0 errors, 0 failures`。

---

## 余力があれば：終わり方も確かめる

トピックが流れても、止めるときにエラーで落ちるノードがあるかもしれない。

| 使うもの | 役割 |
|---|---|
| `@launch_testing.post_shutdown_test()` | 「全部止めた**後で**動かす」印。`TestCase` のクラスの前の行に付ける |
| `proc_info` | テストのメソッドの引数に書くと、止まったプロセスの情報が渡される |
| `launch_testing.asserts.assertExitCodes(proc_info)` | 全プロセスの終了コードが 0 かを確かめる |

書けたら、`pose_logger` の `main` から、`Ctrl+C` の処理（P06 の条件 6）を外して動かしてみる。

**期待される結果:** トピックは流れているのに、`AssertionError: Proc pose_logger-3 exited with code -2` で失敗する
（番号は、launch に書いた順で変わる）。確かめたら元に戻す。

---

## 到達確認

次の 5 問に答えられ、`colcon test` が成功し、ロジックを壊すとテストが失敗すれば、P18 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `turtle_math.py` が `rclpy` を import しないようにしたのはなぜか。
2. `colcon test` の終了コードが `0` だった。テストは合格したと言えるか。どこを見て判断するか。
3. `colcon test-result` の `failure` と `error` は、何が違うか。
4. 結合テストで、`time.sleep(5)` と書かずに、期限つきで待つのはなぜか。
5. launch が壊れているのに、結合テストが合格した。何が起きていたか。どう防ぐか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `ModuleNotFoundError: No module named 'sim_nodes_py'` | 場所が違うか、`python3 -m` を付けずに `pytest` とだけ打った | パッケージのフォルダで `python3 -m pytest` にするか、先に `source install/setup.bash` をする |
| `ModuleNotFoundError: No module named 'sim_nodes_py.turtle_math'` | ファイルの場所か名前が違う | **内側の** `sim_nodes_py/` に置く |
| `collection failure` しか出ない | テストを始める前に import で落ちている | `python3 -m pytest` で直接動かして理由を読む（Step 4.3） |
| 直したのに `colcon test-result` が変わらない | 前の結果を読んでいる | `colcon test` からやり直す。古い結果は `colcon test-result --delete-yes` で消せる |
| 日本語の説明文で `D400` が出る | `。` で終わっている | 半角の `.` で終える |
| `Exception: generate_test_description functions must return a LaunchDescription containing a ReadyToTest action` | `ReadyToTest()` を入れ忘れた | `LaunchDescription` のリストに足す |
| launch が起動せず、期限切れで失敗する | `@pytest.mark.launch_test` を付け忘れた。普通のテストとして動いている | 印を付ける |
| `missing 1 required positional argument: 'proc_info'` | 同上 | 同上 |
| `status` だけが届かない | turtlesim が落ちている | 出力から `could not connect to display` を探す（Step 5.5） |
| `turtle2` のトピックだけが届かない | launch の `num_turtles` の既定値が 1 のまま | Step 6 で壊したところを戻す |
| テストだけだと失敗するのに、別のターミナルで亀を動かしていると合格する | 別のノードのメッセージを受け取っている | `ROS_DOMAIN_ID` を分ける（Step 6.3） |
| `Duplicate package names not supported` | 同じ名前のパッケージが 2 か所にある | `src/` に作ったコピーを消す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. ROS 2 の通信もほかのノードも使わずに、値を渡して返り値を見るだけで試せるようにするため。1 秒足らずで終わるので、何度でも動かせる。
2. 言えない。`colcon test` は、テストが失敗しても `0` で終わる。`colcon test-result --verbose` の `errors` と `failures` が、
   どちらも 0 であることを見る。
3. `failure` は、テストが動いて `assert` が外れたもの。`error` は、import の失敗などで、テストを始められなかったもの。
4. 決まった時間を待つと、速いときは無駄に待ち、遅いときは足りずに失敗する。期限つきなら、届いた時点で先へ進み、
   届かないときだけ期限まで待つ。
5. 同じ `ROS_DOMAIN_ID` で動いていた別のノードのメッセージを受け取っていた。テストを別の `ROS_DOMAIN_ID` で動かす。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす `turtle_math.py`・ノード・launch・テストをコンテナの一時的なワークスペースで動かし、lint の結果・`colcon test` と `colcon test-result` の表示と終了コード・壊したときの失敗の文・画面が無いとき・`ROS_DOMAIN_ID` が同じときと違うときの結果を確認済み（pytest 7.4.4、launch_testing 3.4.11、launch_testing_ros 0.26.12。コードは載せない方針のため省略）。launch のテストは仮の画面（Xvfb）と `offscreen` で動かしたため、noVNC での見え方は未確認。`turtle_follower` は、`turtle_math.py` を呼ぶ形に直しても追いかけることを確認した。PyCharm での操作は未確認 |
