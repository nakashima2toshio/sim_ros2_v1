"""P12: 亀を目標の位置まで動かすアクションサーバ."""

import math
import time

from geometry_msgs.msg import Twist
import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from sim_interfaces.action import MoveTo
from turtlesim.msg import Pose

# 目標との距離がこれより小さくなったら、着いたとみなす。
GOAL_TOLERANCE = 0.1

# 画面の範囲。この外の目標は断る。
FIELD_MIN = 0.0
FIELD_MAX = 11.0


class MoveToServer(Node):
    """一度に 1 つだけ仕事を引き受け、亀を目標まで動かす."""

    def __init__(self):
        super().__init__('move_to_server')
        self.pose = None
        self.busy = False
        self.publisher = self.create_publisher(Twist, 'cmd_vel', 10)
        self.subscription = self.create_subscription(
            Pose, 'pose', self.on_pose, 10)
        self.server = ActionServer(
            self,
            MoveTo,
            'move_to',
            self.execute,
            goal_callback=self.on_goal,
            cancel_callback=self.on_cancel,
        )

    def on_pose(self, pose):
        """最新の位置を覚える."""
        self.pose = pose

    def on_goal(self, goal):
        """引き受けるか断るかを、すぐに答える."""
        if self.pose is None:
            return self.reject('pose not received yet')
        if not (FIELD_MIN <= goal.x <= FIELD_MAX
                and FIELD_MIN <= goal.y <= FIELD_MAX):
            return self.reject(f'out of field: x={goal.x} y={goal.y}')
        if self.busy:
            return self.reject('already working')

        # 実行が始まるまでの間に来た次の頼みも断れるように、ここで印を付ける。
        self.busy = True
        self.get_logger().info(f'accepted: x={goal.x} y={goal.y}')
        return GoalResponse.ACCEPT

    def reject(self, reason):
        """理由をログに出して断る."""
        self.get_logger().warning(f'rejected: {reason}')
        return GoalResponse.REJECT

    def on_cancel(self, goal_handle):
        """やめてと言われたら、いつでも応じる."""
        self.get_logger().info('cancel requested')
        return CancelResponse.ACCEPT

    def execute(self, goal_handle):
        """目標に着くかキャンセルされるまで、亀を動かし続ける."""
        try:
            return self.move(goal_handle)
        finally:
            # どう終わっても、次の仕事を引き受けられるようにする。
            self.busy = False

    def move(self, goal_handle):
        """約 0.1 秒ごとに、位置を見て指令を送る."""
        goal = goal_handle.request
        result = MoveTo.Result()
        while rclpy.ok():
            pose = self.pose
            dx = goal.x - pose.x
            dy = goal.y - pose.y
            distance = math.hypot(dx, dy)
            result.final_distance = distance

            if goal_handle.is_cancel_requested:
                self.publisher.publish(Twist())
                goal_handle.canceled()
                self.get_logger().info(f'canceled at {distance:.2f}')
                return result
            if distance < GOAL_TOLERANCE:
                self.publisher.publish(Twist())
                goal_handle.succeed()
                result.success = True
                self.get_logger().info(f'arrived at {distance:.2f}')
                return result

            self.publisher.publish(self.make_command(dx, dy, pose.theta))
            feedback = MoveTo.Feedback()
            feedback.remaining_distance = distance
            goal_handle.publish_feedback(feedback)
            time.sleep(0.1)
        return result

    def make_command(self, dx, dy, theta):
        """目標のほうを向きながら進む指令を作る."""
        turn = math.atan2(dy, dx) - theta
        # 近いほうへ回るように、差を -π〜π に収める。
        turn = math.atan2(math.sin(turn), math.cos(turn))

        command = Twist()
        command.angular.z = 2.0 * turn
        if abs(turn) < 0.5:
            command.linear.x = min(1.0, math.hypot(dx, dy))
        return command


def main(args=None):
    rclpy.init(args=args)
    node = MoveToServer()
    # execute() が待っている間も、位置とキャンセルを受け取れるようにする。
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
