"""P22: カメラで赤い箱を見つけて、そちらを向くノード."""

import cv2
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist
from message_filters import ApproximateTimeSynchronizer, Subscriber
from nav_msgs.msg import Odometry
import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Image
from sim_nodes_py.color_math import (
    find_center,
    normalize_angle,
    pixel_to_angle,
    red_mask,
    turn_command,
)
from tf_transformations import euler_from_quaternion

# 画像が実時間でこれだけ届かなければ、見えていないものとして止まる。
IMAGE_TIMEOUT = Duration(seconds=1)

GREEN = (0, 255, 0)


class ColorTracker(Node):
    """箱が見えれば向き、見失えば覚えた方角へ戻り、忘れたら探す."""

    def __init__(self):
        super().__init__('color_tracker')
        self.declare_parameter('enable_move', True)
        self.declare_parameter('gain', 1.0)
        self.declare_parameter('max_turn', 0.6)
        self.declare_parameter('tolerance', 0.05)
        self.declare_parameter('min_area', 50)
        self.declare_parameter('fov', 1.047)

        self.bridge = CvBridge()
        # 箱の方角。ロボットが回っても変わらない、odom から見た角度で持つ。
        self.bearing = None
        self.is_driving = False

        self.cmd_publisher = self.create_publisher(Twist, 'cmd_vel', 10)
        self.image_publisher = self.create_publisher(
            Image, 'camera/image_tracked', 10)

        # 撮った瞬間の向きが要るので、時刻の近い画像と odom を組にする。
        # キューは 1。古い画像を順に処理すると、行き過ぎて左右に振れる。
        self.image_subscriber = Subscriber(
            self, Image, 'camera/image_raw', qos_profile=1)
        self.odom_subscriber = Subscriber(
            self, Odometry, 'odom', qos_profile=1)
        self.synchronizer = ApproximateTimeSynchronizer(
            [self.image_subscriber, self.odom_subscriber],
            queue_size=1, slop=0.05)
        self.synchronizer.registerCallback(self.on_image)

        # シミュレーションごと止まっても気づけるように、実際の経過時間で見張る。
        self.steady_clock = Clock(clock_type=ClockType.STEADY_TIME)
        self.image_time = None
        self.watch_timer = self.create_timer(
            0.5, self.watch, clock=self.steady_clock)

    def on_image(self, image_msg, odom_msg):
        """1 枚の画像を見て、回る速さを決める."""
        self.image_time = self.steady_clock.now()
        # bgr8 と書かないと、赤と青が入れ替わったまま渡される。
        image = self.bridge.imgmsg_to_cv2(image_msg, desired_encoding='bgr8')
        center = find_center(
            red_mask(image), self.get_parameter('min_area').value)

        q = odom_msg.pose.pose.orientation
        yaw = euler_from_quaternion([q.x, q.y, q.z, q.w])[2]
        turn, text = self.choose_turn(center, image.shape[1], yaw)
        self.drive(turn)

        if center is not None:
            cv2.circle(image, (round(center[0]), round(center[1])), 8, GREEN, 2)
        self.image_publisher.publish(self.bridge.cv2_to_imgmsg(
            image, encoding='bgr8', header=image_msg.header))

        bearing = '-' if self.bearing is None else f'{self.bearing:.2f}'
        self.get_logger().info(
            f'{text} yaw={yaw:.2f} bearing={bearing} turn={turn:.2f}',
            throttle_duration_sec=1.0)

    def choose_turn(self, center, width, yaw):
        """状態（found・remember・search）を決めて、角速度とログの文を返す."""
        gain = self.get_parameter('gain').value
        max_turn = self.get_parameter('max_turn').value
        tolerance = self.get_parameter('tolerance').value

        if center is not None:
            angle = pixel_to_angle(
                center[0], width, self.get_parameter('fov').value)
            self.bearing = normalize_angle(yaw + angle)
            return (turn_command(angle, gain, max_turn, tolerance),
                    f'found x={center[0]:.1f} angle={angle:.2f}')

        if self.bearing is not None:
            angle = normalize_angle(self.bearing - yaw)
            if abs(angle) >= tolerance:
                return (turn_command(angle, gain, max_turn, tolerance),
                        f'remember angle={angle:.2f}')
            # 覚えた方角を向いたのに見えない。箱はもうそこに無い。
            self.bearing = None

        return max_turn / 2, 'search'

    def drive(self, turn):
        """動いてよければ、角速度を送る."""
        if self.get_parameter('enable_move').value:
            msg = Twist()
            msg.angular.z = turn
            self.cmd_publisher.publish(msg)
            self.is_driving = True
        else:
            self.stop()

    def stop(self):
        """自分が動かしていたときだけ、止まれを 1 回送る."""
        # 動かしていないときに送ると、teleop の指令の邪魔になる。
        if self.is_driving:
            self.cmd_publisher.publish(Twist())
            self.is_driving = False

    def watch(self):
        """画像が途絶えていたら、止めて知らせる."""
        if self.image_time is None:
            return
        if self.steady_clock.now() - self.image_time < IMAGE_TIMEOUT:
            return
        self.stop()
        self.get_logger().warning('no image. stopping')


def main(args=None):
    # Ctrl+C の後も止まれを送れるように、通信を閉じさせない。
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    node = ColorTracker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # DiffDrive は最後の指令を守り続けるので、届くまで待ってから終わる。
        node.stop()
        node.cmd_publisher.wait_for_all_acked(Duration(seconds=1))
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
