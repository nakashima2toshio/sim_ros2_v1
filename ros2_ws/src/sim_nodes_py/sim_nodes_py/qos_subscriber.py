"""P07: 起動時に選んだ QoS で、文字列を受け取るノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String


class QosSubscriber(Node):
    """届いた文字列をログに出す."""

    def __init__(self):
        super().__init__('qos_subscriber')
        self.declare_parameter('reliability', 'reliable')
        self.declare_parameter('durability', 'volatile')
        reliability = self.get_parameter('reliability').value
        durability = self.get_parameter('durability').value

        # QoS は受け口を作るときに決まる。後からパラメータを変えても変わらない。
        qos = QoSProfile(
            depth=3,
            reliability=ReliabilityPolicy.get_from_short_key(reliability),
            durability=DurabilityPolicy.get_from_short_key(durability),
        )
        self.subscription = self.create_subscription(
            String, '/qos_test', self.on_message, qos)
        self.get_logger().info(
            f'reliability={reliability} durability={durability}')

    def on_message(self, msg):
        """届いた中身をログに出す."""
        self.get_logger().info(f'receive: {msg.data}')


def main(args=None):
    rclpy.init(args=args)
    node = QosSubscriber()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
