"""P05: ログを 1 行だけ出して終わるノード."""

import rclpy
from rclpy.node import Node


class HelloNode(Node):
    """起動したことを知らせる."""

    def __init__(self):
        super().__init__('hello_node')
        self.get_logger().info('Hello from sim_nodes_py')


def main(args=None):
    rclpy.init(args=args)
    node = HelloNode()
    # 動かし続ける仕事は無いので、spin() を呼ばずに片付ける。
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
