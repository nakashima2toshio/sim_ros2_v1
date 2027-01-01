"""P12: 亀を動かすように頼み、終わるまで見届けるノード."""

import sys

from action_msgs.msg import GoalStatus
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rclpy.utilities import remove_ros_args
from sim_interfaces.action import MoveTo

# サーバが先に終わっていると返事は来ないので、この秒数であきらめる。
CANCEL_TIMEOUT_SEC = 3.0


class MoveToClient(Node):
    """move_to に頼む口を持つ."""

    def __init__(self):
        super().__init__('move_to_client')
        self.client = ActionClient(self, MoveTo, 'move_to')
        self.goal_handle = None

    def run(self, x, y):
        """頼んで、引き受けてもらい、結果が届くまで待つ."""
        while not self.client.wait_for_server(timeout_sec=1.0):
            self.get_logger().warning('waiting for move_to ...')

        goal = MoveTo.Goal()
        goal.x = x
        goal.y = y
        future = self.client.send_goal_async(
            goal, feedback_callback=self.on_feedback)
        self.wait_for(future)
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error('goal rejected')
            return
        self.goal_handle = goal_handle

        future = goal_handle.get_result_async()
        self.wait_for(future)
        status = future.result().status
        result = future.result().result
        self.get_logger().info(
            f'status={status} ok={status == GoalStatus.STATUS_SUCCEEDED} '
            f'success={result.success} final={result.final_distance:.2f}')

    def wait_for(self, future):
        """返事が来るまで待つ."""
        # 区切って待つ。何も届かないまま待ち続けると、Ctrl+C に気づけない。
        while not future.done():
            rclpy.spin_until_future_complete(self, future, timeout_sec=0.5)

    def on_feedback(self, message):
        """残りの距離を、1 秒に 1 回までログに出す."""
        self.get_logger().info(
            f'remaining {message.feedback.remaining_distance:.2f}',
            throttle_duration_sec=1.0)

    def cancel(self):
        """引き受けてもらった仕事があれば、やめてと頼んで返事を待つ."""
        if self.goal_handle is None:
            return
        self.get_logger().info('cancel...')
        future = self.goal_handle.cancel_goal_async()
        rclpy.spin_until_future_complete(
            self, future, timeout_sec=CANCEL_TIMEOUT_SEC)
        if not future.done():
            self.get_logger().error('no answer from move_to')
            return
        # 断られると、一覧は空になる。
        self.get_logger().info(
            f'canceling={len(future.result().goals_canceling)}')


def main(args=None):
    argv = remove_ros_args(args=args if args is not None else sys.argv)
    try:
        x, y = float(argv[1]), float(argv[2])
    except (IndexError, ValueError):
        print('usage: ros2 run sim_nodes_py move_to_client X Y')
        return 1

    # Ctrl+C の後もキャンセルの返事を受け取れるように、通信を閉じさせない。
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = MoveToClient()
    try:
        node.run(x, y)
    except KeyboardInterrupt:
        node.cancel()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
