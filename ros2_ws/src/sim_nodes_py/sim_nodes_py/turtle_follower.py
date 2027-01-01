"""P15・P18: TF で相手の位置を引き、追いかけるノード."""

import math

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from sim_nodes_py.turtle_math import follow_command
from tf2_ros import Buffer, TransformException, TransformListener


class TurtleFollower(Node):
    """0.1 秒ごとに、自分から見た相手の位置へ向かう指令を送る."""

    def __init__(self):
        super().__init__('turtle_follower')
        self.declare_parameter('target_frame', 'turtle1')
        # 名前空間が /turtle2 なら、自分のフレームは turtle2 になる。
        self.own_frame = self.get_namespace().strip('/')

        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.publisher = self.create_publisher(Twist, 'cmd_vel', 10)
        self.timer = self.create_timer(0.1, self.follow)

    def follow(self):
        """相手の位置を引いて、指令を 1 つ送る."""
        # 毎回読む。動かしたまま、追いかける相手を変えられる。
        target_frame = self.get_parameter('target_frame').value
        try:
            # Time() は「手に入る中でいちばん新しいもの」の意味になる。
            transform = self.buffer.lookup_transform(
                self.own_frame, target_frame, Time())
        except TransformException as e:
            self.get_logger().warning(
                f'{type(e).__name__}: {e}', throttle_duration_sec=1.0)
            return

        x = transform.transform.translation.x
        y = transform.transform.translation.y
        command = Twist()
        command.linear.x, command.angular.z = follow_command(x, y)
        self.publisher.publish(command)
        self.get_logger().info(
            f'x={x:.2f} y={y:.2f} distance={math.hypot(x, y):.2f}',
            throttle_duration_sec=1.0)


def main(args=None):
    rclpy.init(args=args)
    node = TurtleFollower()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
