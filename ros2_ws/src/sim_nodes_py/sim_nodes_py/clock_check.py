"""P20: ノードの時計とコンピュータの時計を並べて見るノード."""

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from tf2_ros import Buffer, TransformException, TransformListener

# TF が届くまでに少しかかるので、この時間だけ前の位置を引く。
TF_DELAY = Duration(seconds=0.5)


class ClockCheck(Node):
    """実時間で 1 秒ごとに、2 つの時計とタイマの回数をログに出す."""

    def __init__(self):
        super().__init__('clock_check')
        self.ticks = 0
        self.wall_clock = Clock(clock_type=ClockType.SYSTEM_TIME)

        # ふつうのタイマはノードの時計に従うので、時計が止まると止まる。
        self.tick_timer = self.create_timer(1.0, self.on_tick)
        # 出力まで止まらないように、こちらは実際の経過時間に従わせる。
        self.report_timer = self.create_timer(
            1.0, self.report, clock=Clock(clock_type=ClockType.STEADY_TIME))

        self.declare_parameter('check_tf', False)
        self.check_tf = self.get_parameter('check_tf').value
        if self.check_tf:
            self.buffer = Buffer()
            self.listener = TransformListener(self.buffer, self)

    def on_tick(self):
        """回数を数えるだけのタイマ."""
        self.ticks += 1

    def report(self):
        """時計の値を 1 行で出す."""
        now = self.get_clock().now()
        ros = now.nanoseconds / 1e9
        wall = self.wall_clock.now().nanoseconds / 1e9
        self.get_logger().info(
            f'ros={ros:.2f} wall={wall:.2f} ticks={self.ticks}')
        if self.check_tf:
            self.report_tf(now)

    def report_tf(self, now):
        """少し前の、odom から見たロボットの位置を引く."""
        # /clock が届く前は now が 0 で、引き算をすると負の時刻になって落ちる。
        if now.nanoseconds < TF_DELAY.nanoseconds:
            return
        try:
            transform = self.buffer.lookup_transform(
                'odom', 'base_footprint', now - TF_DELAY)
        except TransformException as e:
            self.get_logger().warning(f'{type(e).__name__}: {e}')
            return
        self.get_logger().info(
            f'tf x={transform.transform.translation.x:.2f}')


def main(args=None):
    rclpy.init(args=args)
    node = ClockCheck()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
