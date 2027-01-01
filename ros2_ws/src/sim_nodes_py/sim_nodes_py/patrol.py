"""P26: Nav2 に頼んで、4 つの地点を回って戻るプログラム."""

import math
import time

from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy
from rclpy.signals import SignalHandlerOptions

# 名前、x、y、向き（度）。壁から 0.5 m 以上離れた場所を選ぶ。
START = ('出発点', 0.0, 0.0, 0.0)
WAYPOINTS = [
    ('地点1', 0.0, -2.0, 0.0),
    ('地点2', 2.0, 1.0, 90.0),
    ('地点3', 0.0, 2.0, 180.0),
    ('地点4', -2.0, -1.0, -90.0),
    START,
]
CANCEL_TIMEOUT_SEC = 5.0


def make_pose(navigator, x, y, degrees):
    """地図の上の位置と向き（度）から PoseStamped を作る."""
    yaw = math.radians(degrees)
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = x
    pose.pose.position.y = y
    pose.pose.orientation.z = math.sin(yaw / 2)
    pose.pose.orientation.w = math.cos(yaw / 2)
    return pose


def wait_for_nav2(navigator):
    """Nav2 が動ける状態になるまで待つ."""
    navigator.declare_parameter('set_initial_pose', True)
    if navigator.get_parameter('set_initial_pose').value:
        navigator.setInitialPose(make_pose(navigator, *START[1:]))
        navigator.waitUntilNav2Active()
    else:
        # 既定の 'amcl' のままだと、待つ間に初期位置（原点）を送ってしまう。
        navigator.waitUntilNav2Active(localizer='robot_localization')


def go_to(navigator, name, x, y, degrees):
    """1 つの地点へ行き、着いたら True を返す."""
    logger = navigator.get_logger()
    # 断られたのに待つと、1 つ前の仕事の結果が返ってくる。
    if not navigator.goToPose(make_pose(navigator, x, y, degrees)):
        logger.error(f'{name}: 断られた')
        return False

    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        if feedback is not None:
            logger.info(
                f'{name}: 残り {feedback.distance_remaining:.2f} m',
                throttle_duration_sec=3.0)

    result = navigator.getResult()
    if result == TaskResult.SUCCEEDED:
        logger.info(f'{name} に到着')
        return True
    error_code = navigator.result_future.result().result.error_code
    logger.error(f'{name}: {result.name} error_code={error_code}')
    return False


def patrol(navigator):
    """全部の地点を順に回る。行けない地点があっても、次へ進む."""
    missed = [
        name for name, x, y, degrees in WAYPOINTS
        if not go_to(navigator, name, x, y, degrees)
    ]
    navigator.get_logger().info(f'巡回おわり。行けなかった地点: {missed}')


def cancel(navigator):
    """いまの仕事をやめさせて、済むまで待つ."""
    if navigator.result_future is None:
        navigator.get_logger().info('中断した（まだ何も頼んでいない）')
        return
    # cancelTask() は返事を時間の制限なしで待つので、Nav2 が落ちていると、
    # Ctrl+C でも終われなくなる。頼むだけにして、待つ時間はここで区切る。
    navigator.goal_handle.cancel_goal_async()
    deadline = time.monotonic() + CANCEL_TIMEOUT_SEC
    while not navigator.isTaskComplete():
        if time.monotonic() > deadline:
            navigator.get_logger().error('Nav2 からキャンセルの返事が無い')
            return
    navigator.get_logger().info(f'中断した（{navigator.getResult().name}）')


def main(args=None):
    # Ctrl+C の後もキャンセルの返事を受け取れるように、通信を閉じさせない。
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    navigator = BasicNavigator('patrol')
    try:
        wait_for_nav2(navigator)
        patrol(navigator)
    except KeyboardInterrupt:
        # Nav2 は、頼んだ側がいなくなっても仕事を続ける。
        cancel(navigator)
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
