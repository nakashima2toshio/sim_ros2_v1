"""P07: 起動時に選んだ QoS で、番号付きの文字列を送るノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String


class QosPublisher(Node):
    """1 秒ごとに message 1、message 2、… を送る."""

    def __init__(self):
        super().__init__('qos_publisher')
        self.declare_parameter('reliability', 'reliable')
        self.declare_parameter('durability', 'volatile')
        reliability = self.get_parameter('reliability').value
        durability = self.get_parameter('durability').value

        # QoS は送り口を作るときに決まる。後からパラメータを変えても変わらない。
        qos = QoSProfile(
            depth=3,
            reliability=ReliabilityPolicy.get_from_short_key(reliability),
            durability=DurabilityPolicy.get_from_short_key(durability),
        )
        self.publisher = self.create_publisher(String, '/qos_test', qos)
        self.get_logger().info(
            f'reliability={reliability} durability={durability}')

        self.count = 0
        self.timer = self.create_timer(1.0, self.send_message)

    def send_message(self):
        """番号を 1 つ進めて送る."""
        self.count += 1
        msg = String()
        msg.data = f'message {self.count}'
        self.publisher.publish(msg)
        self.get_logger().info(f'send: {msg.data}')


def main(args=None):
    rclpy.init(args=args)
    node = QosPublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
