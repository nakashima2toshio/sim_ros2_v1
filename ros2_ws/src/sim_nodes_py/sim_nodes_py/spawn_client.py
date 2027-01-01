"""P08: turtlesim に頼んで、亀を 3 匹増やすノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from turtlesim.srv import Spawn

# 増やす亀の名前と位置（名前, x, y）。
TURTLES = [
    ('turtle2', 2.0, 2.0),
    ('turtle3', 9.0, 2.0),
    ('turtle4', 9.0, 9.0),
]


class SpawnClient(Node):
    """/spawn に頼む口を持つ."""

    def __init__(self):
        super().__init__('spawn_client')
        self.client = self.create_client(Spawn, '/spawn')

    def wait_for_server(self):
        """相手が見つかるまで、1 秒ごとにログを出しながら待つ."""
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('waiting for /spawn ...')

    def request_spawn(self, name, x, y):
        """1 匹分を頼む。返事は待たずに Future を返す."""
        request = Spawn.Request()
        request.name = name
        request.x = x
        request.y = y
        return self.client.call_async(request)


def main(args=None):
    rclpy.init(args=args)
    node = SpawnClient()
    try:
        node.wait_for_server()
        for name, x, y in TURTLES:
            future = node.request_spawn(name, x, y)
            rclpy.spin_until_future_complete(node, future)
            # 断られても例外は起きない。返事の name が空になる。
            if future.result().name:
                node.get_logger().info(f'spawned: {future.result().name}')
            else:
                node.get_logger().warning(f'failed: {name}')
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
