# P05 パッケージの作成とビルド ★2

| 項目 | 内容 |
|---|---|
| ステージ | S2 rclpy で書く |
| 難易度 / 目安 | ★2 / 2 時間 |
| 使うもの | `ros2 pkg create`、`colcon build`、`rosdep`、エディタ（PyCharm） |
| 作るもの | `sim_nodes_py` パッケージと、ログを 1 行出すだけのノード `hello_node` |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P05 |
| 対応する公式チュートリアル | Using colcon to build packages / Creating a workspace / Creating a package / Managing Dependencies with rosdep |

**目的:** ROS 2 のパッケージの構造と、「書く → 登録する → ビルドする → 読み込む → 実行する」の流れを身につける。

**この演習から、コードは自分で書く。** 本書に載せるのは、作るものの条件、使う API、段階的なヒントまでで、
完成したコードは載せない。ここで作る `sim_nodes_py` は、S2 以降の演習でも使い続ける。

本書のコマンドの出力は、このプロジェクトのコンテナで実際に作って確かめたものである。
確かめ方の詳細は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：場所を確かめる](#0-準備場所を確かめる)
1. [Step 1 パッケージを作る](#step-1-パッケージを作る)
2. [Step 2 中身を読む](#step-2-中身を読む)
3. [Step 3 空のままビルドする](#step-3-空のままビルドする)
4. [Step 4 ノードを書く](#step-4-ノードを書く)
5. [Step 5 登録して実行する](#step-5-登録して実行する)
6. [Step 6 書き換えて試す](#step-6-書き換えて試す)
7. [Step 7 依存を確かめる](#step-7-依存を確かめる)
8. [Step 8 Git に入れるものを確かめる](#step-8-git-に入れるものを確かめる)
9. [到達確認](#到達確認)
10. [うまくいかないとき](#うまくいかないとき)
11. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：場所を確かめる

| 名前 | 開き方 | 役割 |
|---|---|---|
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル C** | Mac で `./scripts/sh.sh` | パッケージの作成・ビルド・実行 |
| **Mac のターミナル** | リポジトリのフォルダ | `git`（Step 8） |

この演習では GUI を使わないので、ブラウザは開かなくてよい。

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

**Mac のフォルダとコンテナの中は、同じものが見えている。** Mac で編集したファイルは、
そのままコンテナでビルドできる。

| Mac（PyCharm） | コンテナ |
|---|---|
| `sim_ros2_v1/ros2_ws/` | `/workspace/ros2_ws/` |

`ros2_ws` を**ワークスペース**と呼ぶ。自分のパッケージは、その中の `src/` に置く。

---

## Step 1 パッケージを作る

**ターミナル C** で、`src/` に移動してから実行する。
`Your Name` と `you@example.com` は自分のものに置き換える。

```bash
cd /workspace/ros2_ws/src
```

```bash
ros2 pkg create sim_nodes_py --build-type ament_python --license Apache-2.0 --dependencies rclpy --maintainer-name "Your Name" --maintainer-email you@example.com
```

> ⚠️ 名前とメールアドレスは `package.xml` と `setup.py` に書き込まれる。
> **GitHub に push すると誰でも見られる**ので、公開してよいアドレスを使う。

**期待される結果（主要な行）:**

```
going to create a new package
package name: sim_nodes_py
...
build type: ament_python
dependencies: ['rclpy']
...
creating ./sim_nodes_py/setup.py
...
creating ./sim_nodes_py/sim_nodes_py/__init__.py
```

| 引数 | 意味 |
|---|---|
| `sim_nodes_py` | パッケージの名前 |
| `--build-type ament_python` | Python のパッケージとして作る |
| `--license Apache-2.0` | ライセンス。`LICENSE` ファイルも作られる |
| `--dependencies rclpy` | 使うパッケージ。`package.xml` に書き込まれる |

> 💡 `--node-name` を付けるとノードのひな形と登録まで自動で作られる。
> **この演習では、登録を自分でするのが目的なので付けない。**

---

## Step 2 中身を読む

PyCharm で `ros2_ws/src/sim_nodes_py/` を開く。

**期待される結果:** 次の構成になっている。

```
sim_nodes_py/
├── LICENSE
├── package.xml
├── setup.cfg
├── setup.py
├── resource/
│   └── sim_nodes_py
├── sim_nodes_py/
│   └── __init__.py
└── test/
    ├── test_copyright.py
    ├── test_flake8.py
    └── test_pep257.py
```

| ファイル | 役割 | この演習で触るか |
|---|---|:-:|
| `sim_nodes_py/`（内側） | **ノードのコードを置く場所** | ✅ |
| `setup.py` | どのコードを、何という名前で実行できるようにするか | ✅ |
| `package.xml` | パッケージの名前・説明・依存 | 説明だけ |
| `setup.cfg` | 実行ファイルの置き場所 | — |
| `resource/` | ROS 2 がパッケージを見つけるための目印 | — |
| `test/` | コードの書き方の検査（P18 で使う） | — |

**同じ名前のフォルダが 2 重になっている**点に注意する。外側がパッケージ全体、内側が Python のコードである。

`package.xml` と `setup.py` を開き、次を確かめる。

- `package.xml` に `<depend>rclpy</depend>` がある（`--dependencies` で指定したもの）
- `setup.py` の最後のほうに `entry_points` があり、`console_scripts` の中が**空**になっている

どちらのファイルにも `TODO: Package description` がある。
**両方とも、このパッケージの説明に書き換える**（例: 自作ノードの練習用パッケージ）。

---

## Step 3 空のままビルドする

ノードを書く前に、ビルドの流れだけを先に確かめる。

### 3.1 ビルドする

**ターミナル C** で、**`ros2_ws` に戻ってから**実行する。

```bash
cd /workspace/ros2_ws
```

```bash
colcon build --symlink-install
```

**期待される結果（時間は環境で変わる）:**

```
Starting >>> sim_nodes_py
Finished <<< sim_nodes_py [0.88s]

Summary: 1 package finished [0.97s]
```

> ⚠️ **ビルドは必ず `ros2_ws` で実行する。** `src/` の中で実行してもエラーにならず、
> `src/` の中に余計な `build/`・`install/`・`log/` ができてしまう。

### 3.2 読み込む前と後を比べる

まだ読み込んでいない状態で、実行してみる。

```bash
ros2 run sim_nodes_py hello_node
```

**期待される結果:**

```
Package 'sim_nodes_py' not found
```

ビルドした結果を読み込んでから、もう一度実行する。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py hello_node
```

**期待される結果:**

```
No executable found
```

**2 つのメッセージの違いが、この先ずっと役に立つ。**

| メッセージ | 意味 | 疑うところ |
|---|---|---|
| `Package '...' not found` | **パッケージ**が見つからない | `source` 忘れ、ビルドしていない |
| `No executable found` | パッケージはあるが、**実行するもの**が無い | `entry_points` の登録、登録後のビルド |

いまはノードをまだ書いていないので、2 つ目が正しい状態である。

> 💡 `source` は**ターミナルごと**に必要である。このコンテナでは、ビルドした後に
> **新しく開いた**ターミナルなら自動で読み込まれる。前から開いていたターミナルでは自分で実行する。

---

## Step 4 ノードを書く

### 4.1 条件

内側の `sim_nodes_py/` に **`hello_node.py`** を作り、次の条件を満たすコードを書く。

| # | 条件 |
|:-:|---|
| 1 | `Node` を継承したクラスを作る（クラス名は自由） |
| 2 | ノードの名前は **`hello_node`** にする |
| 3 | 起動したら、INFO のログを **1 行だけ**出す（文言は自由） |
| 4 | ログを出したら、エラーを出さずに終了する |
| 5 | 起動の入り口になる関数の名前は **`main`** にする |

`print()` ではなく、ROS 2 のログを使う。P04 で見たように、レベルが付き、rqt_console でも見られる。

### 4.2 使う API

| API | 役割 |
|---|---|
| `rclpy.init()` | ROS 2 の通信を使い始める。**ノードを作る前に**呼ぶ |
| `rclpy.node.Node` | ノードの土台になるクラス。作るときにノードの名前を渡す |
| `get_logger()` | そのノードのロガーを返す（`Node` のメソッド） |
| `info(...)` | INFO のログを出す（ロガーのメソッド） |
| `destroy_node()` | ノードを片付ける（`Node` のメソッド） |
| `rclpy.shutdown()` | ROS 2 の通信を使い終える |

### 4.3 ヒント

まず自分で書いてみて、詰まったら上から順に 1 つずつ開く。

<details>
<summary>ヒント 1：全体の形</summary>

ファイルは大きく 3 つの部分になる。

1. 使うものの import
2. ノードのクラス
3. `main` 関数

クラスは「ノードが何をするか」、`main` は「使い始める → ノードを作る → 片付ける」を受け持つ。

</details>

<details>
<summary>ヒント 2：クラスの中</summary>

- 必要なのは `__init__` だけである。
- `__init__` の最初で、親クラス（`Node`）の `__init__` を呼び、そこにノードの名前を渡す。
- その後なら、自分自身（`self`）のメソッドとして `get_logger()` が使える。

</details>

<details>
<summary>ヒント 3：main の中</summary>

呼ぶ順番は次の 4 つである。

1. 通信を使い始める
2. クラスからノードを作る（このとき `__init__` が動き、ログが出る）
3. ノードを片付ける
4. 通信を使い終える

ノードを動かし続ける `rclpy.spin()` は使わない。使うと条件 4 の「終了する」を満たせなくなる（P06 で使う）。

</details>

<details>
<summary>ヒント 4：お手本を読む</summary>

P01 で動かした `talker` のコードが、コンテナに入っている。

```bash
cat /opt/ros/jazzy/lib/python3.12/site-packages/demo_nodes_py/topics/talker.py
```

パブリッシャやタイマなど、いまは要らないものも入っている。
**このうち、今回の条件に必要なのはどれか**を選び出す。

</details>

---

## Step 5 登録して実行する

コードを書いただけでは、`ros2 run` からは見えない。

### 5.1 登録する

`setup.py` の `console_scripts` の中に、1 行を文字列として書き足す。書き方の決まりは次のとおり。

```
実行するときの名前 = パッケージ名.ファイル名:関数名
```

- 実行するときの名前は **`hello_node`** にする
- ファイル名には `.py` を付けない
- Python のリストの要素なので、全体を引用符で囲み、最後に `,` を付ける

<details>
<summary>ヒント：右側の組み立て方</summary>

Python でその関数を import するときの「場所」と同じである。
内側のフォルダ `sim_nodes_py` の中の、`hello_node.py` の中の、`main` 関数を指す。

</details>

### 5.2 ビルドして実行する

**`setup.py` を変えたら、ビルドが要る。** **ターミナル C** で実行する。

```bash
colcon build --symlink-install --packages-select sim_nodes_py
```

`--packages-select` を付けると、指定したパッケージだけをビルドする。

```bash
source install/setup.bash
```

```bash
ros2 run sim_nodes_py hello_node
```

**期待される結果:** 自分で書いた文言が 1 行出て、すぐに終了する。

```
[INFO] [...] [hello_node]: （自分で書いた文言）
```

`[hello_node]` は、Step 4 の条件 2 で付けたノードの名前である。

登録された名前は、次のコマンドで確かめられる。

```bash
ros2 pkg executables sim_nodes_py
```

**期待される結果:**

```
sim_nodes_py hello_node
```

---

## Step 6 書き換えて試す

### 6.1 ビルドせずに反映される変更

`hello_node.py` のログの文言を変えて保存し、**ビルドせずに**実行する。

```bash
ros2 run sim_nodes_py hello_node
```

**期待される結果:** 変えた後の文言が出る。

`--symlink-install` でビルドすると、コピーではなく**元のファイルを参照する**ためである。

| 変えたもの | ビルド |
|---|:-:|
| ノードのコード（`.py`） | 不要 |
| `setup.py`（登録など） | **必要** |

### 6.2 わざと壊して、メッセージを読む

次を 1 つずつ試し、**どんなメッセージが出るか**を見る。確かめたら、毎回元に戻す。

| # | 壊し方 | 出るメッセージ（最後のほうの行） |
|:-:|---|---|
| 1 | `rclpy.init()` を消す | `NotInitializedException: rclpy.init() has not been called.` を含む行 |
| 2 | `main` 関数の名前を変える | `AttributeError: module 'sim_nodes_py.hello_node' has no attribute 'main'` |
| 3 | `hello_node.py` のファイル名を変える | `ModuleNotFoundError: No module named 'sim_nodes_py.hello_node'` |

2 と 3 は、**`setup.py` に登録した場所と、実際のコードが食い違った**ときの症状である。
ビルドのときには確かめられないので、実行して初めて分かる。

---

## Step 7 依存を確かめる

`package.xml` に書いた依存が、環境に入っているかを `rosdep` で確かめる。**ターミナル C** で実行する。

```bash
rosdep install --from-paths src --ignore-src -y
```

**期待される結果:**

```
#All required rosdeps installed successfully
```

`rosdep` は、`package.xml` に書かれた依存を読み、足りないものを入れる道具である。
今回は `rclpy` が最初から入っているので、何も入らない。

新しいパッケージを使い始めたら `package.xml` に `<depend>` を足し、このコマンドを実行する。
**`import` に書くだけでは、ほかの人の環境で動かなくなる。**

---

## Step 8 Git に入れるものを確かめる

**Mac のターミナル**で、リポジトリのフォルダから実行する。

```bash
git status
```

**期待される結果:** `ros2_ws/src/sim_nodes_py/` が新しいファイルとして出る。
`ros2_ws/build/`・`install/`・`log/` は出ない（`.gitignore` に入っている）。

コミットするのは**自分で書いた `src/` の中身だけ**で、ビルドの結果は入れない。
ビルドの結果は、いつでも作り直せるからである。

---

## 到達確認

次の 4 問に答えられ、`ros2 run sim_nodes_py hello_node` で自作のノードが動けば P05 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. `Package '...' not found` と `No executable found` は、それぞれ何が足りないときに出るか。
2. ノードを書いてから `ros2 run` で動かすまでに、コードを書く以外に必要なことを 3 つ挙げよ。
3. ノードのコードを変えたときと、`setup.py` を変えたときで、することはどう違うか。それはなぜか。
4. `colcon build` を `src/` の中で実行すると、何が起きるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `Package 'sim_nodes_py' not found` | `source` していないか、ビルドしていない | `ros2_ws` で `colcon build --symlink-install` → `source install/setup.bash` |
| `No executable found` | `entry_points` に登録していないか、登録した後にビルドしていない | `setup.py` を確かめ、ビルドし直す |
| ビルドで `SyntaxError: unterminated string literal` | `setup.py` に足した行の引用符が閉じていない | エラーに出た行番号の行を直す |
| `ModuleNotFoundError: No module named 'sim_nodes_py.…'` | 登録したファイル名の誤りか、ファイルの置き場所の誤り | **内側**の `sim_nodes_py/` に置いているか、`.py` を付けて登録していないか確かめる |
| `AttributeError: … has no attribute 'main'` | 関数名が登録と違う | コードと `setup.py` の名前を揃える |
| 何も表示されずに終わる | ノードを作っていないか、ログを出していない | `main` の中でクラスからノードを作っているか確かめる |
| 実行したまま終わらない | `rclpy.spin()` を呼んでいる | この演習では使わない。`Ctrl+C` で止める |
| `src/` の中に `build/`・`install/`・`log/` ができた | `src/` の中でビルドした | 中身がその 3 つだけなのを確かめてから、下のコマンドで消す |
| `The directory already exists: ./sim_nodes_py` | すでに作ってある | 続きから進める。作り直すなら、書いたコードが無いのを確かめてから消す |
| `Cannot locate rosdep definition for [...]` | `package.xml` の依存の名前が誤っている | `<depend>` の綴りを直す |
| PyCharm で `rclpy` に赤い線が出る | PyCharm が ROS 2 の場所を知らない | 実行には影響しない。[トラブルシューティング 3.3](../docs/troubleshooting.md#33-pycharm-で-rclpy-が解決されない) を参照 |

`src/` の中に間違えて作ったものを消す場合は、**ターミナル C** で実行する。

```bash
rm -r /workspace/ros2_ws/src/build /workspace/ros2_ws/src/install /workspace/ros2_ws/src/log
```

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. `Package '...' not found` は**パッケージ**が見つからないとき（`source` 忘れ・未ビルド）。
   `No executable found` は、パッケージはあるが**登録された実行名**が見つからないとき
   （`entry_points` の登録漏れ・登録後の未ビルド）。
2. ① `setup.py` の `entry_points` に登録する。② `colcon build` でビルドする。
   ③ `source install/setup.bash` で読み込む。
3. コードの変更は、そのまま実行し直せばよい。`--symlink-install` により、元のファイルが参照されているため。
   `setup.py` の変更は、ビルドが必要である。実行名の登録は、ビルドのときに作られるため。
4. エラーにならずにビルドされ、`src/` の中に `build/`・`install/`・`log/` ができる。
   `ros2_ws/install/` は更新されないので、`source` しても変更が反映されず、混乱のもとになる。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。コンテナの一時的なワークスペースで、パッケージの作成からビルド・実行・`rosdep` までを通して行い、コマンドの出力とエラーメッセージを確認済み。Step 4・5 の条件を満たすコードを実際に書いて動くことも確認した（コードは載せない方針のため省略）。Step 8 は、`src/` に置いたファイルだけが `git status` に出ることを Mac 側で確認。PyCharm での操作は未確認 |
