# P28 Web 連携 ★4

| 項目 | 内容 |
|---|---|
| ステージ | S6 記録・解析・連携 |
| 難易度 / 目安 | ★4 / 8 時間 |
| 使うもの | P19 のシミュレーション、P25 の Nav2、rosbridge、Mac の `uv` と Node.js |
| 作るもの | rosbridge → FastAPI → React の構成で、現在位置の表示・巡回開始・緊急停止を持つ画面 |
| 前提 | [P25](P25_nav2.md) の launch で自律移動できること。[P26](P26_nav2_python.md) の巡回が動くこと |
| 学習計画での位置 | [`docs/learning_plan.md`](../docs/learning_plan.md) 5 章 P28 |
| 対応する公式チュートリアル | 無い（[rosbridge_suite](https://github.com/RobotWebTools/rosbridge_suite) の README と `ROSBRIDGE_PROTOCOL.md`） |

**目的:** ROS 2 の外側のシステムから、ロボットを操作・監視する。
ここで書くコードは、どれも `rclpy` を使わない。

**コードは自分で書く。** 本書に載せるのは、条件・使う API・段階的なヒントまでで、完成したコードは載せない。

本書のコマンドの出力は、このプロジェクトと同じコンテナ（rosbridge_suite 2.7.1、Nav2 1.3.13）と、
Mac（Node.js 24.7.0、FastAPI 0.170.9、websockets 17.4、React 19.3.1、Vite 8.4.6）で確かめた。
位置や時刻の値は、手元では違う。確かめ方の詳細と、確かめていない点は[変更履歴](#変更履歴)に書いた。

---

## 目次

0. [準備：構成とターミナル](#0-準備構成とターミナル)
1. [Step 1 rosbridge と手で話す](#step-1-rosbridge-と手で話す)
2. [Step 2 FastAPI で位置を配る](#step-2-fastapi-で位置を配る)
3. [Step 3 巡回を始める](#step-3-巡回を始める)
4. [Step 4 緊急停止を作る](#step-4-緊急停止を作る)
5. [Step 5 React の画面を作る](#step-5-react-の画面を作る)
6. [Step 6 わざと切る](#step-6-わざと切る)
7. [到達確認](#到達確認)
8. [うまくいかないとき](#うまくいかないとき)
9. [到達確認の答え](#到達確認の答え)

---

## 0. 準備：構成とターミナル

### 0.1 誰が誰と話すか

```mermaid
flowchart LR
    subgraph MAC["Mac（ROS 2 は無い）"]
        W["ブラウザ：React"] <-->|"HTTP・WebSocket"| F["FastAPI :8000"]
    end
    subgraph CON["コンテナ（ROS 2）"]
        R["rosbridge :9090"] <-->|"トピック・アクション"| N["Nav2・Gazebo"]
    end
    F <-->|"WebSocket（JSON）"| R
classDef default fill:#000,stroke:#fff,color:#fff
class W,F,R,N default
style MAC fill:#1a1a1a,stroke:#fff,color:#fff
style CON fill:#1a1a1a,stroke:#fff,color:#fff
```

**rosbridge** は、ROS 2 のトピック・サービス・アクションを、WebSocket の上の JSON に翻訳するノードである。
JSON が扱えれば、どんな言語からでも ROS 2 と話せる。

React から rosbridge へ直接つなぐこともできるが、型の名前・座標の計算・つなぎ直しが、画面のコードに散らばる。
**ROS の事情を知っているのは FastAPI だけ**にして、画面には「位置」と「ボタン 2 つ」だけを見せる。

### 0.2 rosbridge のポートを開ける

いまのコンテナは、9090 番を Mac に公開していない。`docker-compose/docker-compose.yml` の `ports:` で、
`ROSBRIDGE_PORT` の行の先頭の `# ` を消す（P28 のために用意してある行である）。

- **`127.0.0.1:` は消さない。** rosbridge には合言葉が無く、つないだ人は**誰でもロボットを動かせる**。
  `127.0.0.1:` を消すと、同じ Wi-Fi にいる人からもつなげるようになる
- 下の `API_PORT`（8000）の行はそのままでよい。この演習の FastAPI は、コンテナではなく Mac で動かす

保存したら、**Mac** でコンテナを作り直す。ビルドしたものは残る。

```bash
./scripts/up.sh
```

`✗ ポート 9090（ROSBRIDGE_PORT）は既に使われています` と出たら、別のアプリが使っている。
[トラブルシューティング 7.4](../docs/troubleshooting.md#74-起動時にポートが使えない) のとおりに直す。

作り直したら `docker port sim_ros2_v1_ros2 9090` を打つ。**期待される結果:** `127.0.0.1:9090`。`0.0.0.0:9090` と出たら、`127.0.0.1:` を消してしまっている。

### 0.3 ターミナル

| 名前 | 開き方 | 役割 |
|---|---|---|
| **ブラウザ** | `http://localhost:6080/vnc.html` と、Step 5 から `http://localhost:5173` | RViz2 と、自分の画面 |
| **エディタ** | Mac で PyCharm | コードを書く |
| **ターミナル A** | Mac で `./scripts/sh.sh` | シミュレーション |
| **ターミナル B** | Mac で `./scripts/sh.sh` | Nav2 |
| **ターミナル C** | Mac で `./scripts/sh.sh` | rosbridge |
| **ターミナル D** | Mac のまま（`web/backend`） | FastAPI |
| **ターミナル E** | Mac のまま（`web/frontend`） | Vite（React） |
| **ターミナル F** | Mac のまま | 確認のコマンド |

Mac に Node.js があるかを、`node -v` で確かめておく（確認時は `v24.7.0`）。

### 0.4 ロボットを動ける状態にする

**ターミナル A** で実行する。

```bash
ros2 launch sim_gazebo sim.launch.py world:=maze gui:=false
```

**ターミナル B** で実行する。

```bash
ros2 launch sim_navigation navigation.launch.py
```

RViz2 が開いたら、P25 と同じように「2D Pose Estimate」で、原点に x の正の向きの初期位置を与える。

**ターミナル C** で実行する。

```bash
ros2 launch rosbridge_server rosbridge_websocket_launch.xml
```

**期待される結果（主要な行）:** `Rosbridge WebSocket server started on port 9090`

---

## Step 1 rosbridge と手で話す

### 1.1 FastAPI のプロジェクトを作る

FastAPI 用の Python プロジェクトを、リポジトリの `web/backend/` に作る。**ターミナル D**（Mac）で実行する。

```bash
mkdir -p web/backend && cd web/backend
uv init --bare --no-workspace --name web-backend
uv add fastapi uvicorn websockets
```

**期待される結果:** `web/backend/` に `pyproject.toml` と `uv.lock` ができる。
`--no-workspace` は、リポジトリ直下の `pyproject.toml` と切り離すための指定である。

### 1.2 1 行ずつ送る

`websockets` には、手で話すためのコマンドが付いている。**ターミナル D** で実行する。

```bash
uv run websockets ws://127.0.0.1:9090
```

**期待される結果:** `Connected to ws://127.0.0.1:9090.` と出て、入力を待つ。ここに JSON を 1 行で打つ。

```
{"op": "subscribe", "topic": "/odom", "type": "nav_msgs/msg/Odometry", "throttle_rate": 1000}
```

**期待される結果:** 1 秒に 1 回ほど、`{"op":"publish","topic":"\/odom","msg":{...}}` が届く。
届いた行が入力に割り込んでも、そのまま打ってよい。
`msg` の中身は、`ros2 topic echo /odom` と同じ構造である。`throttle_rate` は「最短で何ミリ秒おきに送るか」を表す。

次は、こちらから送る。

```
{"op": "publish", "topic": "/cmd_vel", "type": "geometry_msgs/msg/Twist", "msg": {"angular": {"z": 0.3}}}
```

**期待される結果:** ロボットが回り始める。`msg` に書かなかった項目は 0 になる。
次の 1 行で止める（DiffDrive は最後の指令を守り続ける。P19）。抜けるときは `Ctrl+D` を押す。

```
{"op": "publish", "topic": "/cmd_vel", "type": "geometry_msgs/msg/Twist", "msg": {}}
```

> この 3 行を打つのに、合言葉は 1 つも要らなかった。0.2 で `127.0.0.1:` を残した理由である。

### 1.3 間違えると、どうなるか

`linear` の綴りを `liner` に変えて送る。

```
{"op": "publish", "topic": "/cmd_vel", "type": "geometry_msgs/msg/Twist", "msg": {"liner": {"x": 0.1}}}
```

**期待される結果:** **ターミナル D には何も返ってこない。** エラーは **ターミナル C**（rosbridge）にだけ出る。

```
[ERROR] [...] [rosbridge_websocket]: [Client ...] publish: Message type geometry_msgs/Twist does not have a field liner
```

**送ったのに動かないときは、まず rosbridge のターミナルを見る。**

### 1.4 この演習で使う op

| `op` | 向き | 主なキー |
|---|---|---|
| `subscribe` | 送る | `topic`・`type`・`throttle_rate` |
| `advertise` / `publish` | 送る | `topic`・`type` / `topic`・`msg` |
| `publish` | 届く | `topic`・`msg`（購読したトピックは、この `op` で届く） |
| `send_action_goal` | 送る | `id`・`action`・`action_type`・`args`（Goal の中身）・`feedback`（`true` で途中経過も届く） |
| `action_feedback` / `action_result` | 届く | `id`・`values` / `id`・`values`・`status`・`result` |
| `cancel_action_goal` | 送る | `id`・`action` |
| `call_service` / `service_response` | 送る / 届く | `id`・`service`・`type`・`args` / `id`・`values`・`result` |

**`id` は自分で付ける番号札**である。返事はいつ届くか分からないので、`id` を見て、どの頼みごとの返事かを見分ける。

---

## Step 2 FastAPI で位置を配る

### 2.1 位置をどこから取るか

地図の上での位置には、候補が 2 つある。実測した届き方は、次のとおりだった。

| 取り方 | 走っているとき | 止まっているとき |
|---|---|---|
| `/amcl_pose` | 3.5 秒で 5 回 | **届かない**（動いたときだけ計算するため） |
| `/tf` の `map → odom` と `odom → base_footprint` を重ねる | `odom → base_footprint` が毎秒 27 回ほど | 同じ |

`/amcl_pose` だけだと、画面を後から開いたとき、ロボットが動くまで位置が出ない。**TF を重ねるほう**を使う。
`tf2_ros` は Mac には無いので、重ねる計算を自分で書く。平面の上だけなので、P15 の計算が 2 次元になったものである。

`/tf` には `throttle_rate` を付けない。`/tf` は複数の送り手が 1 つのトピックを使うので、間引くと、
めったに来ないほう（`map → odom`）が捨てられるおそれがある。検証では、合わせて毎秒 55 通ほどだった。

### 2.2 条件

`web/backend/` に 3 つのファイルを作る。

| ファイル | 役割 |
|---|---|
| `geometry.py` | 計算だけ。通信も FastAPI も出てこない |
| `bridge.py` | rosbridge との通信。`Bridge` というクラスにまとめる |
| `main.py` | FastAPI の窓口。rosbridge の JSON は出てこない |

| # | 条件 |
|:-:|---|
| 1 | `geometry.py` に、クォータニオンから向き（yaw）を出す関数と、`(x, y, yaw)` を 2 つ重ねる関数を書く |
| 2 | `Bridge` は、つながったら `/map` と `/tf` を購読し、**いちばん新しい値を覚えておく** |
| 3 | つながらないとき・切れたときは、2 秒待ってつなぎ直す。**これを無限に続ける** |
| 4 | つながっていない間は、位置を `null` にする。**切れる前の古い位置を、今の位置のように見せない** |
| 5 | rosbridge の URL は、環境変数 `ROSBRIDGE_URL` で変えられる（既定 `ws://127.0.0.1:9090`） |

`main.py` の窓口は、この Step では 3 つである。

| 窓口 | 返すもの |
|---|---|
| `GET /api/state` | `connected`・`pose`（`x`・`y`・`yaw`）・`patrol`・`waypoint`・`reason` |
| `GET /api/map` | 地図の `width`・`height`・`resolution`・`origin`・`data`。まだ届いていなければ 503 |
| `WS /ws` | `/api/state` と同じ中身を、0.2 秒ごとに送り続ける |

`patrol`（`idle` で始める）・`waypoint`・`reason` は、Step 3 で使う。

### 2.3 使う API

| API | 役割 |
|---|---|
| `websockets.connect(url, max_size=None)` | つなぐ。`async with` で使う。`max_size=None` は、受け取る大きさの上限を外す |
| `async for m in ws:` | 届いた文字列を 1 つずつ受け取る。切れると抜ける |
| `websockets.WebSocketException` / `OSError` | つながらなかった・切れたときの例外の親 |
| `FastAPI(lifespan=...)` | 起動したときと終わるときの処理を渡す |
| `asyncio.create_task(...)` | 通信のループを、裏で動かし続ける |
| `HTTPException(503, '理由')` | エラーを返す |
| `@app.websocket('/ws')`・`send_json()` | ブラウザ向けの WebSocket |

<details>
<summary>ヒント 1：重ねる計算と、TF の覚え方</summary>

`a` を `map → odom`、`b` を `odom → base_footprint` とする。
`b` の位置を `a` の向きだけ回してから、`a` の位置を足す。向きは 2 つを足す。

- x = a.x + cos(a.yaw)・b.x − sin(a.yaw)・b.y
- y = a.y + sin(a.yaw)・b.x + cos(a.yaw)・b.y

検算の例：`a` = (1, 2, 90°)、`b` = (3, 0, 0°) なら、(1, 5, 90°)。

**TF の覚え方：** `/tf` の 1 通には、`transforms` のリストが入っている。どの 2 つの間の変換かは、
`header.frame_id` と `child_frame_id` で決まる。この 2 つの組をキーにした辞書に、上書きで入れていけばよい。

</details>

<details>
<summary>ヒント 2：つなぎ直しの形と、始める場所</summary>

```
無限ループ
├── try       つなぐ → 購読を頼む → 届いた物を処理し続ける
├── except    つながらなかったことをログに出す
├── finally   connected を偽に、覚えている TF を空にする
└── 2 秒待つ
```

**購読は、つなぎ直すたびに頼み直す。** rosbridge は、切れた相手の購読を覚えていない。

このループを始める場所が `lifespan` である。渡すのは `@asynccontextmanager` を付けた関数で、`yield` の前に `create_task` でループを始め、
`yield` の後で `cancel()` する。`create_task` の戻り値は、変数に持っておく。

</details>

### 2.4 確かめる

**ターミナル D** で起動する。

```bash
uv run uvicorn main:app --port 8000
```

コードを直したら、`Ctrl+C` で止めて起動し直す。

**ターミナル F** で見る。

```bash
curl -s http://127.0.0.1:8000/api/state
```

**期待される結果**

```
{"connected":true,"pose":{"x":-0.05,"y":0.0,"yaw":0.0},"patrol":"idle","waypoint":null,"reason":""}
```

`pose` が `null` のままなら、`map → odom` が無い。つまり、**初期位置を与えていない**（0.4）。

`curl -s http://127.0.0.1:8000/api/map | head -c 200` で、地図も見る。
**期待される結果:** `width`・`height`・`resolution`（0.05）・`origin` と、`data` の数字の列が見える。
`/map` は、地図を配ったときの 1 回しか流れないトピックだが、後からつないでも届いた。
rosbridge が、送り手の QoS（transient_local。P07）に合わせて購読するからである。

`http://127.0.0.1:8000/docs` を開くと、FastAPI が作った窓口の一覧が見られる。

---

## Step 3 巡回を始める

### 3.1 Nav2 に頼む

P26 の `patrol` は、`BasicNavigator` が Nav2 のアクションを呼んでいた。FastAPI からは、同じ Nav2 に
`send_action_goal` で直接頼む。複数の地点をまとめて渡せる `/follow_waypoints` を使う。

| 項目 | 値 |
|---|---|
| `action` / `action_type` | `/follow_waypoints` / `nav2_msgs/action/FollowWaypoints` |
| `args` | `poses`（`PoseStamped` のリスト）。`header.frame_id` は `map` |
| Feedback | `current_waypoint`（いま向かっている地点。**0 から数える**） |
| Result | `missed_waypoints`・`error_code`・`error_msg` |

地点は、P26 と同じ 4 つと出発点である（x、y、向き）。
(0, −2, 0°) → (2, 1, 90°) → (0, 2, 180°) → (−2, −1, −90°) → 出発点 (0, 0, 0°)

### 3.2 条件

| # | 条件 |
|:-:|---|
| 1 | `POST /api/patrol` で巡回を始める。**終わるのを待たずに**すぐ返す |
| 2 | 巡回中にもう一度呼ばれたら、409 を返す。rosbridge につながっていなければ 503 を返す |
| 3 | `patrol` を `idle` → `running` → `done`・`canceled`・`failed` と変える |
| 4 | Feedback が届くたびに `waypoint` を更新する |
| 5 | 失敗したら、理由を `reason` に入れる |
| 6 | 届いた `id` が、自分がいちばん最後に頼んだものと同じときだけ、4 と 5 をする |

`action_result` の `status` は、P12 と同じ番号（4 が成功、5 がキャンセル）である。
**`result` は「結果が返ってきたか」を表す。** 頼むこと自体に失敗すると `result` が `false` になり、`values` には理由の文字列が入る。

<details>
<summary>ヒント：向きをクォータニオンにする</summary>

平面の上の向きなら、`z` = sin(yaw / 2)、`w` = cos(yaw / 2) だけでよい。`x` と `y` は書かなければ 0 になる。
角度はラジアンに直してから計算する。

</details>

### 3.3 確かめる

**ターミナル F** で頼む。

```bash
curl -s -X POST http://127.0.0.1:8000/api/patrol
```

続けて、何度か `/api/state` を見る。

**期待される結果**

- `patrol` が `running` になり、`pose` が変わっていく
- `waypoint` が 0 から 1 ずつ増え、最後に `patrol` が `done` になる（検証では約 85 秒かかった）
- 巡回中にもう一度 `POST` すると、409 が返る

Nav2 が準備中だと、すぐに `failed` になる。`reason` は `Action goal was rejected` である。
**位置が出ていても、Nav2 の準備が終わっているとは限らない。** 少し待ってから頼み直す。

---

## Step 4 緊急停止を作る

止めるだけなら簡単に見える。ところが、**どれか 1 つの方法だけでは、止まらない場面がある。** 先に実験で確かめる。

### 4.1 3 つの止め方を比べる

検証で、`/odom` の速さを見ながら試した結果である。

| 場面 | 自分の `id` で `cancel_action_goal` | `/cmd_vel` に 0 を 1 回送る | サービスで全部キャンセル |
|---|---|---|---|
| 自分が頼んだ巡回の途中 | 止まる（0.5 秒ほど） | **止まらない**（0.49 → 0.36 → 0.40 m/s） | 止まる |
| 頼んだ側が、一度切れてつなぎ直した | **止まらない**（何も起きない） | **止まらない** | 止まる |
| Nav2 ではなく、teleop などの指令で走っている | 頼んだ仕事が無い | 止まる | **止まらない**（0.10 m/s のまま） |

- 0 を送っても、走っている最中の Nav2 が、すぐ次の指令で上書きする
- rosbridge が `id` を覚えているのは、**その接続の間だけ**である。FastAPI を起動し直すと、前の `id` は通じない。
  しかも、**頼んだ側が切れても、巡回は続く**
- キャンセルは「Nav2 の仕事」を止めるだけで、ほかの誰かの指令は止めない

だから、**全部キャンセルしてから、0 を送る。** 順番も、この順でなければならない。

### 4.2 全部キャンセルする

アクションのキャンセルは、中身はサービスである（P12）。`<アクション名>/_action/cancel_goal` を直接呼ぶ。

| 項目 | 値 |
|---|---|
| `service` | `/follow_waypoints/_action/cancel_goal` |
| `type` | `action_msgs/srv/CancelGoal` |
| `args` | `{}`。**どの Goal かを書かないと、全部**という意味になる |
| 返事の `values.goals_canceling` | キャンセルした Goal のリスト。空なら、頼まれていた仕事は無かった |

### 4.3 条件

| # | 条件 |
|:-:|---|
| 1 | `POST /api/stop` は、`/follow_waypoints` と `/navigate_to_pose` の**両方**を、4.2 の方法で全部キャンセルする |
| 2 | その後で、`/cmd_vel` に速さ 0 の `Twist` を送る |
| 3 | キャンセルした数を返す |
| 4 | **巡回中でなくても使える。** `patrol` が何であっても断らない |
| 5 | 返事が 3 秒来なければ、待つのをやめて次へ進む |

`/navigate_to_pose` も止めるのは、RViz2 の「2D Goal Pose」や P26 の `patrol` が、こちらを使うからである。

<details>
<summary>ヒント：返事を待つ</summary>

サービスの返事は、`async for` のループの中に届く。待つ側と受け取る側が、別の場所になる。
`asyncio.get_running_loop().create_future()` で「返事の入れ物」を作り、`id` をキーにした辞書に入れておく。
受け取る側が `set_result()` で中身を入れ、待つ側は `await asyncio.wait_for(入れ物, 3)` で待つ。

返事を待っている間に切れると、返事は永久に来ない。`finally` で、残っている入れ物を `cancel()` しておく。

</details>

### 4.4 確かめる

巡回を始め、走っている間に、**ターミナル F** で止める。

```bash
curl -s -X POST http://127.0.0.1:8000/api/stop
```

**期待される結果:** `{"canceled":1}` か `{"canceled":2}` が返り、`/api/state` の `pose` が変わらなくなる。`patrol` は `canceled` になる。
`/follow_waypoints` は、中で `/navigate_to_pose` を呼んでいる。両方を数えると 2 になり、先に片方が片付いていれば 1 になる。

もう一度打つと `{"canceled":0}` が返る。止まっているときに押しても、困ることは起きない。

> ⚠️ **これは本物の非常停止ではない。** ブラウザ・FastAPI・rosbridge・Nav2 のどれか 1 つでも止まっていれば効かない。
> 実機では、モーターの電源を直接切る物理的なボタンが別に要る。

---

## Step 5 React の画面を作る

### 5.1 プロジェクトを作る

**ターミナル E**（Mac）で、リポジトリの直下から実行する。

```bash
mkdir -p web/frontend/src && cd web/frontend
npm init -y
npm install react react-dom
npm install -D vite @vitejs/plugin-react
```

次に、`package.json` を 2 か所直す。

- `"type"` を `"module"` にする
- `"scripts"` に `"dev": "vite"`・`"build": "vite build"`・`"test": "node --test"` を書く

`npm install` で入った部品は `node_modules/` に入る。リポジトリの `.gitignore` に書いてあるので、Git には入らない。
**`package.json` と `package-lock.json` のほうは、Git に入れる。** この 2 つがあれば、部品はいつでも入れ直せる。

### 5.2 条件

| ファイル | 役割 |
|---|---|
| `index.html` | `<div id="root">` と、`/src/main.jsx` を読み込む `<script type="module">` |
| `vite.config.js` | React のプラグインと、`/api`・`/ws` を FastAPI（8000）へ回す設定 |
| `src/mapMath.js` / `src/mapMath.test.js` | 地図の座標を画面の座標に変える**計算だけ** / その試験 |
| `src/main.jsx` / `src/App.jsx` | 画面 |

| # | 条件 |
|:-:|---|
| 1 | `/api/map` の地図を `<canvas>` に描く。壁は黒、通れる所は白、分からない所は灰色 |
| 2 | `/ws` で届く位置を、点と、向きを表す短い線で重ねる |
| 3 | 「巡回開始」は、つながっていて、巡回中でないときだけ押せる |
| 4 | **「緊急停止」は、いつでも押せる。** 目立つ色にする |
| 5 | つながっているか・`patrol`・`waypoint`・失敗の理由を文字で出す |
| 6 | `/ws` が切れたら、2 秒後につなぎ直す。切れている間は、それと分かるように出す |

### 5.3 地図の座標を画面の座標にする

`/map` の `data` は、**左下のマスから始まり**、右へ、そして上へ進む。画面の座標は**左上が原点**で、下へ行くほど y が増える。

| 値 | 意味 |
|---|---|
| `origin` | 地図の**左下の角**が、`map` フレームのどこか（検証では (−3.2, −3.2)） |
| `resolution` | 1 マスの長さ。0.05 m |
| `data` の値 | −1 が不明、0 が通れる、100 が壁 |

1 マスを `scale` 画素で描くとして、位置 (x, y) は次の順で変換する。

1. `origin` を引いて、`resolution` で割る → 左下から数えて何マス目か
2. y だけ、`height` から引く → 上下をひっくり返す
3. `scale` を掛ける

**先に試験を書く。** `mapMath.test.js` に、次の 2 つを書いて `npm test` で確かめる
（幅と高さが 128、`origin` が (−3.2, −3.2)、`scale` が 4 のとき）。

| 位置 | 画面 | 意味 |
|---|---|---|
| (0, 0) | (256, 256) | 中央 |
| (−3.2, 3.2) | (0, 0) | 地図の左上の角が、画面の左上 |

`node:test` と `node:assert/strict` は、Node.js に最初から入っている。割り算の誤差があるので、
`===` ではなく、差が小さいことで比べる。

<details>
<summary>ヒント 1：vite.config.js</summary>

`server.proxy` に、`/api` と `/ws` の 2 つを書く。`/ws` は、`target` を `ws://127.0.0.1:8000` にして `ws: true` を付ける。

これで、ブラウザから見ると、画面も API も同じ `localhost:5173` になる。
別々の番号のまま `fetch` すると、ブラウザの決まり（CORS）で止められるので、FastAPI の側に許可の設定が要る。

</details>

<details>
<summary>ヒント 2：App.jsx の useEffect の分け方</summary>

| 何を | いつ動かすか |
|---|---|
| `/ws` につなぐ。閉じたら `setTimeout` でつなぎ直す | 最初の 1 回 |
| `/api/map` を取る。503 なら 1 秒後にもう一度 | `connected` が変わったとき |
| `<canvas>` に描く | 地図か状態が変わったとき |

1 つ目の後始末では、`close()` の前に「もうつなぎ直さない」という印を付ける。付けないと、画面を閉じた後もつなぎ続ける。

**向きの線**の先は、点から向き `yaw` の方向へ進んだ所である。画面は上下が逆なので、`sin` のほうだけ**引く**。

</details>

### 5.4 確かめる

`npm test` を打つ。**期待される結果:** `pass 2`、`fail 0`。続けて、画面を起動する。

```bash
npm run dev
```

**期待される結果（ターミナル E）:** `Local:   http://localhost:5173/` が出る。

ブラウザで `http://localhost:5173` を開く。**期待される結果（ブラウザ）**

- 迷路の壁が黒く描かれ、出発点の場所にロボットの点がある（画面のどこになるかは、P24 で作った地図による）
- 「巡回開始」を押すと、点が地図の上を動き、`waypoint` が増えていく。ボタンは押せなくなる
- 「緊急停止」を押すと、点が止まり、もう一度「巡回開始」が押せる

---

## Step 6 わざと切る

### 6.1 rosbridge を止める

巡回中に、**ターミナル C** を `Ctrl+C` で止める。

**期待される結果**

- 画面が「ロボットと切断」の表示になり、点が消える。`curl` で見ると `connected` は `false`、`pose` は `null` である
- **ロボットは、走り続ける。** Nav2 は、頼んだ相手がいなくなったことを知らない
- 「緊急停止」を押しても 503 で、**止められない**

**ターミナル C** で、もう一度起動する。FastAPI は触らない。

**期待される結果:** 数秒で位置が戻る。**走り続けていた分だけ、別の場所にいる。** 「緊急停止」もまた効く。4.1 で「自分の `id`」に頼らない作りにしたのは、このためである。

ここで `patrol` を何と表示するかは、設計の判断である。頼んだ巡回がどうなったかは、もう分からない。
`running` のままにすると嘘になりうるし、`idle` に戻すと走っていないように見える。
検証に使った実装では `unknown` にして、`/api/stop` を呼ぶと `canceled` に変わるようにした。

### 6.2 アクションの型を間違える

`action_type` を `nav2_msgs/action/FollowWaypoint`（最後の `s` が無い）にして、巡回を始める。

**期待される結果:** `patrol` が `failed` になり、`reason` に理由が入る
（`Unable to import action class FollowWaypoint from package nav2_msgs. Caused by ...`）。

トピックの間違い（1.3）と違い、アクションは**失敗が返ってくる**。`action` の名前を間違えたときは `No action server available` になる。

確かめたら直し、すべてのターミナルを `Ctrl+C` で止める。

---

## 到達確認

ブラウザのボタンで巡回が始まり、地図の上に現在位置が表示され、次の 5 問に答えられたら、P28 は完了である。
答えは[最後の章](#到達確認の答え)にある。

1. React から rosbridge へ直接つながず、間に FastAPI を置いたのはなぜか。理由を 2 つ挙げよ。
2. `docker-compose.yml` の `127.0.0.1:` を消すと、何が起きるか。
3. 位置の表示に `/amcl_pose` だけを使うと、どんなときに困るか。
4. 緊急停止で、キャンセルと「速さ 0」の両方が要るのはなぜか。順番を逆にするとどうなるか。
5. 巡回中に FastAPI を起動し直した。ロボットはどうなるか。前に付けた `id` でキャンセルできるか。

---

## うまくいかないとき

| 症状 | 原因 | 対処 |
|---|---|---|
| FastAPI のログに `InvalidMessage` が 2 秒ごとに出る | ポートは開いているが、rosbridge が動いていない | **ターミナル C** で rosbridge を起動する |
| `ConnectionRefusedError` が続く | 9090 が公開されていない | 0.2。`docker port sim_ros2_v1_ros2 9090` で確かめる |
| `pose` が `null` のまま | 初期位置を与えていないので、`map → odom` が無い | RViz2 の「2D Pose Estimate」 |
| すぐ `failed` になり、`Action goal was rejected` | Nav2 の準備が終わっていない | 少し待って頼み直す。`ros2 lifecycle get /waypoint_follower` で `active` か見る（P17） |
| `No action server available` | Nav2 が動いていないか、`action` の名前が違う | `ros2 action list` で確かめる |
| 緊急停止を押しても走り続ける | 0 を先に送っている。または `/navigate_to_pose` をキャンセルしていない | Step 4.1 と 4.3 |
| 点が上下逆の場所に出る | y をひっくり返していない | Step 5.3 |
| 画面の `fetch` が 404 になる | `vite.config.js` の `proxy` が無いか、番号が違う | Step 5.3 のヒント 1。直したら Vite を起動し直す |
| `address already in use`（8000） | ほかの開発サーバが使っている | `--port 8001` にし、`vite.config.js` もそろえる |

それでも解決しない場合は、[`docs/troubleshooting.md`](../docs/troubleshooting.md) を参照する。

---

## 到達確認の答え

1. 型の名前・座標の計算・つなぎ直しを 1 か所にまとめられる。画面からできることを「巡回開始」と「停止」だけに絞れる
   （rosbridge に直接つなげると、何でも送れてしまう）。利用者の確認を後から足す場所にもなる。
2. 同じネットワークにいる人が、誰でも rosbridge につなげるようになる。合言葉が無いので、ロボットを動かせてしまう。
3. ロボットが止まっているとき。`/amcl_pose` は動いたときだけ届くので、後から画面を開くと、動き出すまで位置が出ない。
4. キャンセルは Nav2 の仕事だけを止め、teleop などの指令は止めない。速さ 0 は、それを止める。
   逆の順にすると、0 を送った後も Nav2 が次の指令を出し、走り続ける。
5. 走り続ける。Nav2 は、頼んだ側が切れたことを知らない。`id` は切れた接続のものなので、もう通じない。
   `cancel_goal` のサービスで、全部キャンセルする。

---

## 変更履歴

| 日付 | 内容 |
|---|---|
| 2027-01-01 | 初版。条件を満たす FastAPI と React を書き、P20 までの条件を満たすロボットと Nav2（既定の設定）を動かした検証用のコンテナ（同じイメージ。rosbridge_suite 2.7.1、Nav2 1.3.13）と、Mac の一時フォルダで確認した（Node.js 24.7.0、FastAPI 0.170.9、uvicorn 0.58.0、websockets 17.4、React 19.3.1、Vite 8.4.6。コードは載せない方針のため省略）。Step 1 の手打ちは疑似端末で、Step 2〜4 は Vite の中継を通した HTTP と WebSocket で、巡回 1 周・409・503・緊急停止・rosbridge を止めて起動し直したときの動きを確認。4.1 の速さと 2.1 の頻度は実測。Step 5 は `npm test`・`vite build`・`npm run dev` の中継まで。ブラウザでの見え方は、次の行のとおり後から確認した。`docker-compose.yml` の変更は、設定の読み込み（`docker compose config`）だけを確認し、`./scripts/up.sh` での作り直しは、次の行のとおり後から確認した。初期位置は、RViz2 ではなく `/initialpose` への配信で与えた |
| 2027-01-01 | P24 の条件で作った地図と P25 の launch（設定は既定のまま）を動かし、条件を満たす画面をブラウザで開いて確認。地図と現在位置の表示、「巡回開始」で走り出すこと、走っている途中の「緊急停止」で止まること（約 4 cm 進んで停止） |
| 2027-01-01 | 0.2 のとおりに 9090 を有効にして `./scripts/up.sh` で作り直し、`docker port` が `127.0.0.1` になること、別のアプリが使っていると止まって知らせることを、名前とポートを変えた一時的なコンテナで確認。`node_modules/` は、リポジトリの `.gitignore` に入れたので 5.1 の説明を変更 |
