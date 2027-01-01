"""P06・P10: 亀の位置をログに出し、自分の型でも配信するノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sim_interfaces.msg import TurtleStatus
from turtlesim.msg import Pose

# x か y がこの範囲を出たら、壁に近いとみなす。
WALL_MIN = 1.0
WALL_MAX = 10.0


class PoseLogger(Node):
    """位置が届くたびに状態を配信し、1 秒に 1 回までログに出す."""

    def __init__(self):
        super().__init__('pose_logger')
        self.publisher = self.create_publisher(
            TurtleStatus, '/turtle1/status', 10)
        self.subscription = self.create_subscription(
            Pose, '/turtle1/pose', self.on_pose, 10)

    def on_pose(self, pose):
        """届いた位置を配信して、ログに出す."""
        near_wall = (
            pose.x < WALL_MIN or pose.x > WALL_MAX
            or pose.y < WALL_MIN or pose.y > WALL_MAX
        )

        status = TurtleStatus()
        status.name = 'turtle1'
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
