"""P13: deadlock_demo を直したノード。人手と許可の両方を足してある."""

import rclpy
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from std_srvs.srv import Trigger

# 相手がこの秒数のうちに答えなければ、あきらめる。
CALL_TIMEOUT_SEC = 2.0


class DeadlockFixed(Node):
    """頼まれたら、別のサービスに頼んで、その返事を使って答える."""

    def __init__(self):
        super().__init__('deadlock_fixed')
        # 待たれる側（返事の受け取り）を、待つ側（サービスの関数）と別のグループにする。
        self.client_group = MutuallyExclusiveCallbackGroup()
        # 止まってはいけない脈も、さらに別のグループにする。
        self.timer_group = MutuallyExclusiveCallbackGroup()

        self.client = self.create_client(
            Trigger, 'turtle_distance', callback_group=self.client_group)
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('waiting for turtle_distance ...')

        self.service = self.create_service(
            Trigger, 'turtle_report', self.on_request)
        self.count = 0
        self.timer = self.create_timer(
            0.5, self.beat, callback_group=self.timer_group)

    def beat(self):
        """ノードが生きているかを見るための脈を打つ."""
        self.count += 1
        self.get_logger().info(f'beat {self.count}')

    def on_request(self, request, response):
        """距離を尋ねて、報告を返す."""
        self.get_logger().info('before call')
        answer = self.client.call(
            Trigger.Request(), timeout_sec=CALL_TIMEOUT_SEC)
        self.get_logger().info('after call')
        if answer is None:
            response.success = False
            response.message = 'no answer from turtle_distance'
        else:
            response.success = answer.success
            response.message = f'distance: {answer.message}'
        return response


def main(args=None):
    rclpy.init(args=args)
    node = DeadlockFixed()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
