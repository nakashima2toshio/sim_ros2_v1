"""P08: turtle1 と turtle2 の距離を答えるノード."""

import math

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_srvs.srv import Trigger
from turtlesim.msg import Pose


class DistanceServer(Node):
    """2 匹の最新の位置を覚えておき、尋ねられたら距離を返す."""

    def __init__(self):
        super().__init__('distance_server')
        # まだ受け取っていない間は None にしておく。
        self.pose1 = None
        self.pose2 = None
        self.subscription1 = self.create_subscription(
            Pose, '/turtle1/pose', self.on_pose1, 10)
        self.subscription2 = self.create_subscription(
            Pose, '/turtle2/pose', self.on_pose2, 10)
        self.service = self.create_service(
            Trigger, '/turtle_distance', self.on_request)

    def on_pose1(self, pose):
        """Turtle1 の位置を覚える."""
        self.pose1 = pose

    def on_pose2(self, pose):
        """Turtle2 の位置を覚える."""
        self.pose2 = pose

    def on_request(self, request, response):
        """覚えている位置から距離を計算して返す."""
        # 覚えているのは最後に届いた位置なので、亀が消えた後も答えてしまう（P08 の 6.4）。
        if self.pose1 is None or self.pose2 is None:
            response.success = False
            response.message = 'pose not received yet'
        else:
            distance = math.hypot(
                self.pose1.x - self.pose2.x, self.pose1.y - self.pose2.y)
            response.success = True
            response.message = f'{distance:.2f}'

        self.get_logger().info(
            f'answer: success={response.success} message={response.message}')
        return response


def main(args=None):
    rclpy.init(args=args)
    node = DistanceServer()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
