"""P13: わざと固まるノード。コールバックの中で返事を待ってしまう."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_srvs.srv import Trigger


class DeadlockDemo(Node):
    """頼まれたら、別のサービスに頼んで、その返事を使って答える."""

    def __init__(self):
        super().__init__('deadlock_demo')
        self.client = self.create_client(Trigger, 'turtle_distance')
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('waiting for turtle_distance ...')

        self.service = self.create_service(
            Trigger, 'turtle_report', self.on_request)
        self.count = 0
        self.timer = self.create_timer(0.5, self.beat)

    def beat(self):
        """ノードが生きているかを見るための脈を打つ."""
        self.count += 1
        self.get_logger().info(f'beat {self.count}')

    def on_request(self, request, response):
        """距離を尋ねて、報告を返す."""
        self.get_logger().info('before call')
        # 返事を取り込むのは spin の仕事なのに、ここで止まっているので誰も取り込めない。
        answer = self.client.call(Trigger.Request())
        self.get_logger().info('after call')
        response.success = answer.success
        response.message = f'distance: {answer.message}'
        return response


def main(args=None):
    rclpy.init(args=args)
    node = DeadlockDemo()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
