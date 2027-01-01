"""P06・P10・P11・P18: 亀の位置をログに出し、自分の型でも配信するノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sim_interfaces.msg import TurtleStatus
from sim_nodes_py.turtle_math import is_near_wall
from turtlesim.msg import Pose


class PoseLogger(Node):
    """位置が届くたびに状態を配信し、1 秒に 1 回までログに出す."""

    def __init__(self):
        super().__init__('pose_logger')
        # 名前空間が /turtle2 なら、担当は turtle2 になる。
        self.turtle_name = self.get_namespace().strip('/')
        self.publisher = self.create_publisher(TurtleStatus, 'status', 10)
        self.subscription = self.create_subscription(
            Pose, 'pose', self.on_pose, 10)

    def on_pose(self, pose):
        """届いた位置を配信して、ログに出す."""
        near_wall = is_near_wall(pose.x, pose.y)

        status = TurtleStatus()
        status.name = self.turtle_name
        status.x = pose.x
        status.y = pose.y
        status.near_wall = near_wall
        self.publisher.publish(status)

        text = f'x={pose.x:.2f} y={pose.y:.2f}'
        if near_wall:
            self.get_logger().warning(text, throttle_duration_sec=1.0)
        else:
            self.get_logger().info(text, throttle_duration_sec=1.0)


def main(args=None):
    rclpy.init(args=args)
    node = PoseLogger()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
