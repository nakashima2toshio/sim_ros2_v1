"""P15: 亀の位置を TF として配るノード."""

from geometry_msgs.msg import TransformStamped
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from tf2_ros import TransformBroadcaster
from tf_transformations import quaternion_from_euler
from turtlesim.msg import Pose


class TurtleTfBroadcaster(Node):
    """位置が届くたびに、world から見た亀の位置と向きを配る."""

    def __init__(self):
        super().__init__('turtle_tf_broadcaster')
        # 名前空間が /turtle2 なら、担当は turtle2 になる。
        self.turtle_name = self.get_namespace().strip('/')
        self.broadcaster = TransformBroadcaster(self)
        self.subscription = self.create_subscription(
            Pose, 'pose', self.on_pose, 10)

    def on_pose(self, pose):
        """届いた位置を、TF の形に直して配る."""
        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = 'world'
        transform.child_frame_id = self.turtle_name
        transform.transform.translation.x = pose.x
        transform.transform.translation.y = pose.y

        x, y, z, w = quaternion_from_euler(0.0, 0.0, pose.theta)
        transform.transform.rotation.x = x
        transform.transform.rotation.y = y
        transform.transform.rotation.z = z
        transform.transform.rotation.w = w
        self.broadcaster.sendTransform(transform)


def main(args=None):
    rclpy.init(args=args)
    node = TurtleTfBroadcaster()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
