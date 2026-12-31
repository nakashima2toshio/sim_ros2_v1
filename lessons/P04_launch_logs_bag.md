# P04 launch・ログ・bag の操作 ★1

| 項目 | 内容 |
|---|---|
| ステージ | S1 観察する（CLI のみ・コードは書かない） |
| 難易度 / 目安 | ★1 / 2 時間 |
| 使うもの | turtlesim（`multisim.launch.py`）、`ros2 launch`、`rqt_console`、`ros2 bag`、ブラウザ（noVNC） |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P04 |
| 対応する公式チュートリアル | Launching nodes / Using rqt_console to view logs / Recording and playing back data |

**目的:** 複数のノードをまとめて起動し、ログを絞り込み、操作を記録して再生する。
どれも、この先の演習で**毎回のように使う道具**である。

本書のコマンドの出力は、このプロジェクトのコンテナ（turtlesim 1.8.4）で実行して確かめたものである。
確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：画面とターミナルを揃える](#0-準備画面とターミナルを揃える)
1. [Step 1 launch でまとめて起動する](#step-1-launch-でまとめて起動する)
2. [Step 2 まとめて止める](#step-2-まとめて止める)
3. [Step 3 ログを見る](#step-3-ログを見る)
4. [Step 4 ログレベルを変えて起動する](#step-4-ログレベルを変えて起動する)
5. [Step 5 操作を記録する](#step-5-操作を記録する)
6. [Step 6 記録を再生する](#step-6-記録を再生する)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：画面とターミナルを揃える

[P01](P01_observe_nodes.md#0-準備画面とターミナルを揃える) と同じ構成を使う。

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` →「**接続**」 | 亀の画面と rqt_console を見る |
| **ターミナル A** | Mac で `./scripts/sh.sh` | launch や turtlesim を動かす |
| **ターミナル B** | Mac で `./scripts/sh.sh` | rqt_console や teleop を動かす |
| **ターミナル C** | Mac で `./scripts/sh.sh` | 確認・記録・再生のコマンドを打つ |

Mac でコンテナを起動していなければ、先に起動する。

```bash
./scripts/up.sh
```

P03 までの turtlesim や teleop が残っていたら、`Ctrl+C` で止めておく。

---

## Step 1 launch でまとめて起動する

これまでは、ノード 1 つごとにターミナルを 1 枚使った。
**launch ファイルは「どのノードを、どんな設定で起動するか」を書いたファイル**で、
コマンド 1 つで複数のノードを起動できる。

### 1.1 起動する

**ターミナル A** で実行する。turtlesim に付いてくる launch ファイルを使う。

```bash
ros2 launch turtlesim multisim.launch.py
```

**期待される結果（ターミナル A、主要な行）:**

```
[INFO] [launch]: All log files can be found below /root/.ros/log/...
[INFO] [launch]: Default logging verbosity is set to INFO
[INFO] [turtlesim_node-1]: process started with pid [...]
[INFO] [turtlesim_node-2]: process started with pid [...]
[turtlesim_node-1] [INFO] [...] [turtlesim1.turtlesim]: Starting turtlesim with node name /turtlesim1/turtlesim
[turtlesim_node-2] [INFO] [...] [turtlesim2.turtlesim]: Starting turtlesim with node name /turtlesim2/turtlesim
```

2 つのノードのログが 1 枚のターミナルに混ざって出る。
**行の先頭の `[turtlesim_node-1]` が、どちらのログかを示している。**

**期待される結果（ブラウザ）:** turtlesim のウィンドウが 2 つ開く。
重なって 1 つに見えるときは、タイトルバーをドラッグしてずらす。

### 1.2 名前がぶつからないことを確かめる

**ターミナル C** で実行する。

```bash
ros2 node list
```

**期待される結果:**

```
/turtlesim1/turtlesim
/turtlesim2/turtlesim
```

P01 の Step 6.3 で同じノードを 2 つ起動したときは、名前が同じで警告が出た。
今回は、launch ファイルがノードごとに**名前空間**（`turtlesim1`・`turtlesim2`）を付けているので、
名前が分かれている。トピックの名前も分かれている。

```bash
ros2 topic list
```

**期待される結果（主要な行）:**

```
/turtlesim1/turtle1/cmd_vel
/turtlesim1/turtle1/pose
/turtlesim2/turtle1/cmd_vel
/turtlesim2/turtle1/pose
```

片方だけを動かしてみる。

```bash
ros2 topic pub --once /turtlesim1/turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}}"
```

**期待される結果（ブラウザ）:** 片方の亀だけが前に進む。

### 1.3 launch ファイルの中身を読む

**ターミナル C** で実行する。

```bash
cat /opt/ros/jazzy/share/turtlesim/launch/multisim.launch.py
```

**期待される結果（主要な行）:**

```python
def generate_launch_description():
    return LaunchDescription([
        launch_ros.actions.Node(
            namespace='turtlesim1', package='turtlesim',
            executable='turtlesim_node', output='screen'),
        launch_ros.actions.Node(
            namespace='turtlesim2', package='turtlesim',
            executable='turtlesim_node', output='screen'),
    ])
```

`package` と `executable` は、`ros2 run turtlesim turtlesim_node` に書いていたものと同じである。
**いまは読めれば十分**で、自分で書くのは P14、名前空間を詳しく学ぶのは P11 である。

---

## Step 2 まとめて止める

**ターミナル A** で `Ctrl+C` を 1 回押す。

**期待される結果（ターミナル A、主要な行）:**

```
[INFO] [turtlesim_node-1]: process has finished cleanly [pid ...]
[INFO] [turtlesim_node-2]: process has finished cleanly [pid ...]
```

**期待される結果（ブラウザ）:** 2 つのウィンドウが両方とも閉じる。

**launch で起動したものは、launch を止めればまとめて止まる。**

---

## Step 3 ログを見る

### 3.1 ログの重要度

ログには 5 段階の重要度（ログレベル）がある。

| レベル | 使われる場面 | turtlesim での例 |
|---|---|---|
| DEBUG | 開発中の細かい情報 | （ふだんは表示されない） |
| INFO | 正常な動作の記録 | `Spawning turtle [turtle1] ...` |
| WARN | 続けられるが、注意が必要 | `Oh no! I hit the wall! ...` |
| ERROR | 処理が失敗した | `A turtle named [turtle2] already exists` |
| FATAL | 続けられない | — |

### 3.2 rqt_console で見る

**ターミナル A** で turtlesim を起動する。

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B** で rqt_console を起動する。

```bash
ros2 run rqt_console rqt_console
```

**期待される結果（ブラウザ）:** `Console` というウィンドウが開く。上から順に次の 3 つの欄がある。

| 欄 | 内容 |
|---|---|
| 一覧 | 届いたログ。`Message`・`Severity`（レベル）・`Node` などの列がある |
| `Exclude Messages...` | 条件に合うログを**隠す** |
| `Highlight Messages...` | 条件に合うログを目立たせる |

**ターミナル C** で、亀を壁にぶつけ続ける。

```bash
ros2 topic pub -r 1 /turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 5.0}}"
```

**期待される結果（ブラウザ）:** 亀が壁に着くと、一覧に `Severity` が `Warn` の行が**次々と増える**。

```
Oh no! I hit the wall! (Clamping from [x=11.144445, y=5.544445])
```

数秒見たら、ターミナル C で `Ctrl+C` を押して止める。

### 3.3 ログを絞り込む

大量の警告に、ほかのログが埋もれている。`Exclude Messages...` の欄にある
`...with severities:` の **`Warn` をクリックして選ぶ**。

**期待される結果（ブラウザ）:** 一覧から `Warn` の行が隠れる。もう一度クリックすると戻る。

**ターミナル C** で、わざと失敗する頼み方をする（P03 の Step 2.2 と同じ考え方）。

```bash
ros2 service call /kill turtlesim/srv/Kill "{name: 'nobody'}"
```

**期待される結果（ブラウザ）:** 一覧に `Error` の行が 1 つ増える。

```
Tried to kill turtle [nobody], which does not exist
```

`Warn` を隠していれば、この行がすぐ見つかる。
**たくさんのログの中から見たいものだけを残す**のが、rqt_console の役目である。

> 💡 rqt_console は、`/rosout` というトピックを受け取って表示している。
> P01 で「どのノードにも自動で付く」と書いたトピックの正体がこれである。

確認したら、ターミナル B で `Ctrl+C` を押して rqt_console を止める。

---

## Step 4 ログレベルを変えて起動する

rqt_console は、出たログを**見る側**で絞り込む。ノードが**出す側**のレベルも変えられる。

**ターミナル A** で turtlesim を `Ctrl+C` で止め、WARN 以上だけを出す設定で起動する。

```bash
ros2 run turtlesim turtlesim_node --ros-args --log-level warn
```

**期待される結果（ターミナル A）:** いつもの `Starting turtlesim ...` と `Spawning turtle ...` が
**出ない**。これらは INFO だからである。ウィンドウはいつもどおり開く。

逆に、細かい情報まで出すこともできる。`Ctrl+C` で止めてから実行する。

```bash
ros2 run turtlesim turtlesim_node --ros-args --log-level debug
```

**期待される結果（ターミナル A）:** `[DEBUG]` の行が大量に流れる。
自分のコードではない部分（`rclcpp` や `rcl`）のログまで出るため、ふだんは使わない。

`Ctrl+C` で止める。

---

## Step 5 操作を記録する

**bag は、トピックに流れたデータを時刻と一緒に保存したもの**である。
同じ状況を何度でも再現できるので、不具合の調査に欠かせない。

### 5.1 turtlesim と teleop を起動する

**ターミナル A:**

```bash
ros2 run turtlesim turtlesim_node
```

**ターミナル B:**

```bash
ros2 run turtlesim turtle_teleop_key
```

### 5.2 記録を始める

**ターミナル C** で実行する。

```bash
ros2 bag record -o bags/p04 --topics /turtle1/cmd_vel
```

**期待される結果（ターミナル C、主要な行）:**

```
[INFO] [...] [rosbag2_recorder]: Starting recording to 'bags/p04'
[INFO] [...] [rosbag2_recorder]: Recording...
[INFO] [...] [rosbag2_recorder]: Subscribed to topic '/turtle1/cmd_vel'
```

**`Subscribed to topic` が出てから操作を始める。** それより前の操作は記録されない。

| 引数 | 意味 |
|---|---|
| `-o bags/p04` | 保存先のフォルダ。`/workspace/ros2_ws/bags/p04` にできる |
| `--topics /turtle1/cmd_vel` | 記録するトピック |

### 5.3 亀を動かす

**ターミナル B をクリックして**、次の順にキーを押す。
**1 つ押すごとに、亀が止まるまで待つ。**

`↑` → `←` → `↑` → `←` → `↑`

終わったら、**ターミナル C** で `Ctrl+C` を押して記録を止める。

**期待される結果（ターミナル C、最後の方の行）:**

```
[INFO] [...] [rosbag2_recorder]: Recording stopped
```

続けて、亀の最後の位置をメモしておく。

```bash
ros2 topic echo /turtle1/pose --once
```

**期待される結果（上の順に 1 回ずつ押した場合）:** 次の値に近くなる。

```
x: 5.424014568328857
y: 5.796837329864502
theta: -2.251185417175293
```

### 5.4 記録の中身を見る

```bash
ros2 bag info bags/p04
```

**期待される結果（主要な行。時間は押した速さで変わる）:**

```
Files:             p04_0.mcap
Storage id:        mcap
Duration:          6.149280586s
Messages:          5
Topic information: Topic: /turtle1/cmd_vel | Type: geometry_msgs/msg/Twist | Count: 5 | Serialization Format: cdr
```

`Count: 5` は、キーを押した回数である。

---

## Step 6 記録を再生する

### 6.1 teleop を止め、亀を最初の状態に戻す

**ターミナル B** で `Ctrl+C` を押して teleop を止める。
再生するのは記録した指令なので、teleop は要らない。

**ターミナル C** で実行する。

```bash
ros2 service call /reset std_srvs/srv/Empty
```

**期待される結果（ブラウザ）:** 亀が中央に戻り、線が消える。

### 6.2 再生する

```bash
ros2 bag play bags/p04 --delay 3
```

**期待される結果（ブラウザ）:** 3 秒ほど待ってから、**誰もキーを押していないのに**、亀が記録したときと同じように動く。

再生が終わったら位置を見て、5.3 のメモと比べる。

```bash
ros2 topic echo /turtle1/pose --once
```

**期待される結果:** メモした値と同じか、ごく近い値になる。

> ⚠️ **`--delay 3` を付けないと、最初の指令が亀に届かない。**
> 再生を始めた直後は、まだ turtlesim が見つかっていないためである。
> 1〜2 件が抜けて、違う動きになる。P02 の `pub --once` と `echo` の話と同じ原因である。

### 6.3 `/reset` せずにもう一度再生する

```bash
ros2 bag play bags/p04 --delay 3
```

**期待される結果（ブラウザ）:** 動き方は同じだが、**いまいる場所から**動き出すので、違う場所で終わる。

記録したのは**指令**（「2.0 で前に進め」）であって、**位置**ではない。
だから、出発点が違えば結果も変わる。

### 6.4 後片付け

各ターミナルで `Ctrl+C` を押して、動いているものを止める。

`bags/` は `.gitignore` に入っているので、記録が Git に入ることはない。
消したい場合は、**ターミナル C** で実行する。

```bash
rm -r bags/p04
```

これで **S1（観察する）は終わり**である。次の P05 からは、自分でパッケージを作る。

---

## 到達確認

次の 4 問に答えられたら P04 は完了である。答えは[最後の章](#到達確認の答え)にある。

1. 亀の操作を記録し、再生して**同じ動きを再現**できたか。そのために気をつけることを 2 つ挙げよ。
2. `multisim.launch.py` で起動した 2 つの turtlesim は、なぜ名前がぶつからないのか。
3. rqt_console で絞り込むのと、`--log-level` を変えて起動するのは、何が違うか。
4. `/turtle1/cmd_vel` の代わりに `/turtle1/pose` だけを記録して再生したら、亀は動くか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| `file '...' was not found in the share directory of package ...` | launch ファイル名の綴りが違う | `ls /opt/ros/jazzy/share/turtlesim/launch` で名前を確かめる |
| ウィンドウが 1 つしか見えない | 2 つが重なっている | タイトルバーをドラッグしてずらす。`ros2 node list` で 2 つあるか確かめる |
| rqt_console に何も出ない | まだログが出ていないか、`Exclude Messages...` で隠している | 選んだレベルを解除し、Step 3.2 の `pub` でログを出す |
| `Output folder 'bags/p04' already exists.` | 同じ名前の記録がある | `-o bags/p04_2` のように名前を変えるか、`rm -r bags/p04` で消してから記録する |
| `ros2 bag info` の `Messages` が 0 | 記録が始まる前に操作したか、トピック名が違う | `Subscribed to topic` が出てから操作する |
| 再生すると、動きが途中から始まったように見える | 最初の指令が届いていない | `--delay 3` を付ける |
| 再生すると、違う場所で終わる | 出発点が違う | 再生の前に `/reset` を呼ぶ |
| 再生した位置が、メモと少しだけずれる | 亀が止まる前に次のキーを押していて、指令が届く間隔のわずかな差が出た | 1 つ押すごとに止まるまで待って、記録し直す |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. ① 再生の前に `/reset` を呼び、**出発点を揃える**。
   ② `--delay 3` を付け、**turtlesim が見つかってから**再生を始める。
2. launch ファイルが、ノードごとに違う**名前空間**（`turtlesim1`・`turtlesim2`）を付けているため。
   ノード名もトピック名も、先頭に名前空間が付いて別の名前になる。
3. rqt_console は、出たログを**見る側**で隠すだけなので、いつでも表示に戻せる。
   `--log-level` は、ノードが**出す側**のレベルを変えるので、出さなかったログは後から見られない。
4. 動かない。`/turtle1/pose` は turtlesim が**送り出す**トピックで、受け取ってはいない
   （P01 の Step 4.2 で見た Subscribers に無い）。動かすには、受け取っている `cmd_vel` が要る。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-31 | 初版。コマンドの出力とログは実機（turtlesim 1.8.4）で確認済み。再生は、`--delay 3` を付けると 3 回とも元と同じ位置で終わり、付けないと 6 回とも一致しなかった。rqt_console の画面は、コンテナ内の仮想画面の画像で確認。`Warn` をクリックすると隠れ、もう一度クリックすると戻ることは、コンテナに入っている rqt_console のソースで確認（画面での操作は未確認）。noVNC のブラウザ経由の見え方（ウィンドウの重なり方など）も未確認 |
