"""P17: 準備・開始・停止を、外から指示できるノード."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.lifecycle import LifecycleNode, TransitionCallbackReturn
from std_msgs.msg import String


class ManagedPublisher(LifecycleNode):
    """動作中のときだけ、数を増やしながら heartbeat を配信する."""

    def __init__(self):
        super().__init__('managed_publisher')
        self.declare_parameter('period', 1.0)
        # どちらも、外から指示されるまで作らない。
        self.pub = None
        self.timer = None
        self.period = None
        self.count = 0

    def on_configure(self, state):
        """設定を読み、パブリッシャを作る."""
        self.get_logger().info('on_configure')
        self.period = self.get_parameter('period').value
        if self.period <= 0.0:
            self.get_logger().error(
                f'period must be greater than 0: {self.period}')
            return TransitionCallbackReturn.FAILURE

        self.count = 0
        self.pub = self.create_lifecycle_publisher(String, 'heartbeat', 10)
        return super().on_configure(state)

    def on_activate(self, state):
        """配信を始める."""
        self.get_logger().info('on_activate')
        self.timer = self.create_timer(self.period, self.beat)
        # パブリッシャを有効にするのは、元のクラスの処理である。呼ばないと何も届かない。
        return super().on_activate(state)

    def on_deactivate(self, state):
        """配信を止める。パブリッシャと数は残す."""
        self.get_logger().info('on_deactivate')
        self.remove_timer()
        return super().on_deactivate(state)

    def on_cleanup(self, state):
        """準備したものを片付ける."""
        self.get_logger().info('on_cleanup')
        self.release()
        return super().on_cleanup(state)

    def on_shutdown(self, state):
        """終わる前の片付けをする。どの状態からも呼ばれる."""
        self.get_logger().info('on_shutdown')
        self.release()
        return super().on_shutdown(state)

    def beat(self):
        """数を 1 つ増やして配信する."""
        self.count += 1
        msg = String()
        msg.data = f'count: {self.count}'
        self.pub.publish(msg)
        self.get_logger().info(msg.data)

    def remove_timer(self):
        """タイマがあれば片付ける."""
        if self.timer is not None:
            self.destroy_timer(self.timer)
            self.timer = None

    def release(self):
        """タイマとパブリッシャを、あるものだけ片付ける."""
        self.remove_timer()
        if self.pub is not None:
            self.destroy_lifecycle_publisher(self.pub)
            self.pub = None


def main(args=None):
    rclpy.init(args=args)
    node = ManagedPublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
