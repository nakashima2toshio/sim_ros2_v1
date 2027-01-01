"""P15: turtle1 の左 2 m に、動かないフレーム carrot を付けるノード."""

from geometry_msgs.msg import TransformStamped
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster


class StaticFrame(Node):
    """起動したときに 1 回だけ配り、後から来た相手のために動き続ける."""

    def __init__(self):
        super().__init__('static_frame')
        self.broadcaster = StaticTransformBroadcaster(self)

        transform = TransformStamped()
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.header.frame_id = 'turtle1'
        transform.child_frame_id = 'carrot'
        # 向きは触らない。初めから「回転なし」の (0, 0, 0, 1) が入っている。
        transform.transform.translation.y = 2.0
        self.broadcaster.sendTransform(transform)


def main(args=None):
    rclpy.init(args=args)
    node = StaticFrame()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
