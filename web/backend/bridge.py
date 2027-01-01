"""P28: rosbridge との通信。型の名前や JSON の形を知っているのは、ここだけ."""

import asyncio
import itertools
import json
import logging
import math
import uuid

import websockets

from geometry import compose, quaternion_from_yaw, yaw_from_quaternion

RECONNECT_SEC = 2
REPLY_TIMEOUT_SEC = 3

PATROL_ACTION = '/follow_waypoints'
# 巡回のほかに、RViz2 や P26 の patrol が使うアクションも止める。
STOP_ACTIONS = (PATROL_ACTION, '/navigate_to_pose')

# x、y、向き（度）。P26 と同じ 4 地点と出発点。
WAYPOINTS = (
    (0.0, -2.0, 0.0),
    (2.0, 1.0, 90.0),
    (0.0, 2.0, 180.0),
    (-2.0, -1.0, -90.0),
    (0.0, 0.0, 0.0),
)

# action_msgs/msg/GoalStatus の番号
SUCCEEDED = 4
CANCELED = 5

logger = logging.getLogger('uvicorn.error')


class NotConnectedError(Exception):
    """rosbridge につながっていない."""


class PatrolRunningError(Exception):
    """もう巡回している."""


class Bridge:
    """rosbridge につなぎ続け、届いた値のうち、いちばん新しいものを覚えておく."""

    def __init__(self, url):
        self.url = url
        self.ws = None
        self.map = None
        self.transforms = {}    # (親, 子) -> (x, y, yaw)
        self.patrol = 'idle'
        self.waypoint = None
        self.reason = ''
        self.goal_id = None     # いちばん最後に頼んだ巡回
        self.replies = {}       # id -> サービスの返事を入れる Future
        # id は、頼みごとと返事を結び付ける番号札。起動し直しても重ならないようにする。
        self.ids = (f'web-{uuid.uuid4().hex[:8]}-{i}' for i in itertools.count())

    # --- つなぐ --------------------------------------------------------------

    async def run(self):
        """切れたら 2 秒待ってつなぎ直す。これを無限に続ける."""
        while True:
            try:
                # /map は大きいので、受け取る大きさの上限を外す。
                async with websockets.connect(self.url, max_size=None) as ws:
                    await self.serve(ws)
                logger.warning('rosbridge: disconnected')
            except (OSError, websockets.WebSocketException) as e:
                logger.warning('rosbridge: %s: %s', type(e).__name__, e)
            finally:
                self.forget()
            await asyncio.sleep(RECONNECT_SEC)

    async def serve(self, ws):
        """購読を頼み、切れるまで、届いた物を処理し続ける."""
        # rosbridge は切れた相手の購読を覚えていないので、つなぐたびに頼む。
        # /tf は間引かない。めったに来ない map → odom が捨てられるおそれがある。
        for message in (
            {'op': 'subscribe', 'topic': '/map',
             'type': 'nav_msgs/msg/OccupancyGrid'},
            {'op': 'subscribe', 'topic': '/tf',
             'type': 'tf2_msgs/msg/TFMessage'},
            # 先に知らせておく。送る直前だと、相手とつながる前に送ってしまう。
            {'op': 'advertise', 'topic': '/cmd_vel',
             'type': 'geometry_msgs/msg/Twist'},
        ):
            await ws.send(json.dumps(message))
        self.ws = ws
        logger.info('rosbridge: connected to %s', self.url)
        async for text in ws:
            try:
                self.receive(json.loads(text))
            except Exception:
                # 読めない 1 通のために、ループごと止まらないようにする。
                logger.exception('rosbridge: cannot read %.200s', text)

    def forget(self):
        """切れたときに、いまの状態ではなくなったものを消す."""
        self.ws = None
        # 残しておくと、切れる前の古い位置を、今の位置のように見せてしまう。
        self.transforms.clear()
        # 頼んだ巡回がどうなったかは、もう分からない。Nav2 は走り続けている。
        if self.patrol == 'running':
            self.patrol = 'unknown'
            self.goal_id = None
        for future in self.replies.values():
            if not future.done():
                future.set_exception(NotConnectedError('disconnected'))
        self.replies.clear()

    async def send(self, **message):
        """1 通送る。つながっていなければ NotConnectedError を出す."""
        if self.ws is None:
            raise NotConnectedError('not connected')
        try:
            await self.ws.send(json.dumps(message))
        except websockets.ConnectionClosed as e:
            raise NotConnectedError(str(e)) from e

    # --- 受け取る ------------------------------------------------------------

    def receive(self, message):
        """届いた 1 通を、種類ごとに振り分ける."""
        op = message.get('op')
        if op == 'publish' and message['topic'] == '/tf':
            self.on_tf(message['msg'])
        elif op == 'publish' and message['topic'] == '/map':
            self.on_map(message['msg'])
        elif op == 'service_response':
            future = self.replies.get(message.get('id'))
            if future is not None and not future.done():
                future.set_result(message)
        elif op in ('action_feedback', 'action_result'):
            # 前に頼んだ巡回の知らせが、遅れて届くことがある。
            if message.get('id') != self.goal_id:
                return
            if op == 'action_feedback':
                self.waypoint = message['values']['current_waypoint']
            else:
                self.on_result(message)

    def on_tf(self, msg):
        """どの 2 つの間の変換かをキーにして、上書きで覚える."""
        for item in msg['transforms']:
            transform = item['transform']
            key = (item['header']['frame_id'], item['child_frame_id'])
            self.transforms[key] = (
                transform['translation']['x'],
                transform['translation']['y'],
                yaw_from_quaternion(transform['rotation']),
            )

    def on_map(self, msg):
        """地図を、画面で使う項目だけにして覚える."""
        info = msg['info']
        origin = info['origin']['position']
        self.map = {
            'width': info['width'],
            'height': info['height'],
            'resolution': info['resolution'],
            'origin': {'x': origin['x'], 'y': origin['y']},
            'data': msg['data'],
        }

    def on_result(self, message):
        """巡回が終わった."""
        self.goal_id = None
        values = message['values']
        if not message['result']:
            # 頼むこと自体に失敗した。values には理由の文字列が入る。
            self.fail(str(values))
        elif message['status'] == CANCELED:
            self.patrol = 'canceled'
        elif message['status'] != SUCCEEDED:
            self.fail(values.get('error_msg')
                      or f"error_code={values.get('error_code')}")
        elif values['missed_waypoints']:
            # 行けない地点があっても、Nav2 は「成功」と答える（P26）。
            missed = [w['index'] for w in values['missed_waypoints']]
            self.fail(f'missed waypoints: {missed}')
        else:
            self.patrol = 'done'

    def fail(self, reason):
        """失敗したことと、その理由を覚える."""
        self.patrol = 'failed'
        self.reason = reason
        logger.warning('patrol failed: %s', reason)

    # --- FastAPI から使う ----------------------------------------------------

    def state(self):
        """画面に見せる、いまの状態."""
        return {
            'connected': self.ws is not None,
            'pose': self.pose(),
            'patrol': self.patrol,
            'waypoint': self.waypoint,
            'reason': self.reason,
        }

    def pose(self):
        """地図の上の位置。分からなければ None."""
        # /amcl_pose は動いたときしか届かないので、TF を 2 つ重ねて求める。
        map_to_odom = self.transforms.get(('map', 'odom'))
        odom_to_base = self.transforms.get(('odom', 'base_footprint'))
        if map_to_odom is None or odom_to_base is None:
            return None
        x, y, yaw = compose(map_to_odom, odom_to_base)
        return {'x': x, 'y': y, 'yaw': yaw}

    async def start_patrol(self):
        """巡回を頼む。終わるのは待たない."""
        if self.ws is None:
            raise NotConnectedError('not connected')
        if self.patrol == 'running':
            raise PatrolRunningError('already running')
        # 送る前に変えておくと、続けて 2 回呼ばれても 2 回は頼まない。
        self.goal_id = next(self.ids)
        self.patrol = 'running'
        self.waypoint = None
        self.reason = ''
        await self.send(
            op='send_action_goal',
            id=self.goal_id,
            action=PATROL_ACTION,
            action_type='nav2_msgs/action/FollowWaypoints',
            args={'poses': [
                {
                    'header': {'frame_id': 'map'},
                    'pose': {
                        'position': {'x': x, 'y': y},
                        'orientation': quaternion_from_yaw(
                            math.radians(degrees)),
                    },
                }
                for x, y, degrees in WAYPOINTS
            ]},
            feedback=True,
        )

    async def stop(self):
        """全部の仕事をキャンセルしてから、速さ 0 を送る。キャンセルした数を返す."""
        # 順番を逆にすると、0 を送った後に、Nav2 が次の指令で走らせてしまう。
        counts = await asyncio.gather(
            *(self.cancel_all(action) for action in STOP_ACTIONS))
        # Nav2 ではなく teleop などの指令で走っているときは、これで止まる。
        await self.send(
            op='publish', topic='/cmd_vel',
            type='geometry_msgs/msg/Twist', msg={})
        if self.patrol == 'unknown':
            self.patrol = 'canceled'
        return sum(counts)

    async def cancel_all(self, action):
        """アクションの仕事を全部キャンセルして、その数を返す."""
        # 自分の id でのキャンセルは、つなぎ直すと通じない。サービスを直接呼び、
        # どの仕事かを書かなければ、誰が頼んだ仕事でも全部止まる。
        request_id = next(self.ids)
        future = asyncio.get_running_loop().create_future()
        self.replies[request_id] = future
        try:
            await self.send(
                op='call_service', id=request_id,
                service=f'{action}/_action/cancel_goal',
                type='action_msgs/srv/CancelGoal', args={})
            reply = await asyncio.wait_for(future, REPLY_TIMEOUT_SEC)
        except TimeoutError:
            logger.warning('%s: no reply to cancel', action)
            return 0
        finally:
            self.replies.pop(request_id, None)
        if not reply['result']:
            logger.warning('%s: cannot cancel: %s', action, reply['values'])
            return 0
        return len(reply['values']['goals_canceling'])
