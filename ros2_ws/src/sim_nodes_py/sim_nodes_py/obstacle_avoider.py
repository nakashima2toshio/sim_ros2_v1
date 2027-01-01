"""P21: LiDAR で壁を避けながら走るノード."""

import math

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.duration import Duration
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import LaserScan
from sim_nodes_py.scan_math import decide, sector_min

# scan がこの時間より古ければ、見えていないものとして止まる。
SCAN_TIMEOUT = Duration(seconds=1)

SIDE_ANGLE = math.radians(60)
HALF_WIDTH = math.radians(30)


class ObstacleAvoider(Node):
    """scan を見て、0.1 秒ごとに動き方を決めて指令を送る."""

    def __init__(self):
        super().__init__('obstacle_avoider')
        self.declare_parameter('stop_distance', 0.5)
        self.declare_parameter('linear_speed', 0.2)
        self.declare_parameter('angular_speed', 0.8)

        self.scan = None
        self.scan_time = None
        self.position = None
        self.distance = 0.0
        self.turning = 0

        self.publisher = self.create_publisher(Twist, 'cmd_vel', 10)
        # BEST_EFFORT で受ければ、送る側の信頼性がどちらでも届く。
        self.scan_subscription = self.create_subscription(
            LaserScan, 'scan', self.on_scan, qos_profile_sensor_data)
        self.odom_subscription = self.create_subscription(
            Odometry, 'odom', self.on_odom, 10)
        # 指令をコールバックで出すと、scan が途絶えたときに止めるきっかけが無い。
        self.timer = self.create_timer(0.1, self.control)

    def on_scan(self, scan):
        """届いたスキャンと、届いた時刻を覚える."""
        self.scan = scan
        self.scan_time = self.get_clock().now()

    def on_odom(self, odom):
        """走った距離を足していく."""
        x = odom.pose.pose.position.x
        y = odom.pose.pose.position.y
        if self.position is not None:
            self.distance += math.hypot(
                x - self.position[0], y - self.position[1])
        self.position = (x, y)

    def control(self):
        """まわりを見て、指令を 1 つ送る."""
        if self.is_scan_old():
            self.stop()
            self.get_logger().warning(
                'no scan. stopping', throttle_duration_sec=1.0)
            return

        front = self.look(0.0)
        left = self.look(SIDE_ANGLE)
        right = self.look(-SIDE_ANGLE)
        ratio, turning = decide(
            front, left, right,
            self.get_parameter('stop_distance').value, self.turning)
        if turning != 0 and turning != self.turning:
            self.get_logger().info(
                f'turn {"left" if turning > 0 else "right"} '
                f'front={front:.2f} left={left:.2f} right={right:.2f}')
        self.turning = turning

        msg = Twist()
        msg.linear.x = ratio * self.get_parameter('linear_speed').value
        msg.angular.z = turning * self.get_parameter('angular_speed').value
        self.publisher.publish(msg)
        self.get_logger().info(
            f'front={front:.2f} v={msg.linear.x:.2f} w={msg.angular.z:.2f} '
            f'distance={self.distance:.1f}',
            throttle_duration_sec=5.0)

    def is_scan_old(self):
        """まだ届いていないか、最後に届いてから時間がたっていれば True を返す."""
        if self.scan is None:
            return True
        return self.get_clock().now() - self.scan_time >= SCAN_TIMEOUT

    def look(self, center):
        """向き center のまわりで、いちばん近い距離を返す."""
        scan = self.scan
        return sector_min(
            scan.ranges, scan.angle_min, scan.angle_increment,
            scan.range_min, scan.range_max, center, HALF_WIDTH)

    def stop(self):
        """止まれの指令を送る."""
        self.turning = 0
        self.publisher.publish(Twist())


def main(args=None):
    # Ctrl+C の後も止まれを送れるように、通信を閉じさせない。
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = ObstacleAvoider()
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    try:
        # 区切って待つ。/clock が来ないとタイマも動かず、Ctrl+C に気づけない。
        while True:
            executor.spin_once(timeout_sec=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        # DiffDrive は最後の指令を守り続けるので、届くまで待ってから終わる。
        node.stop()
        node.publisher.wait_for_all_acked(Duration(seconds=1))
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
