"""P27: サービスで頼まれた間だけ、走行を bag に記録するノード."""

from datetime import datetime
import os

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import (
    DurabilityPolicy,
    QoSProfile,
    ReliabilityPolicy,
)
import rosbag2_py
# 公開の部品には無い（rosbag2 0.26 の時点）。
from rosbag2_py._storage import QoS as StorageQoS
from sensor_msgs.msg import LaserScan
from std_srvs.srv import Trigger
from tf2_msgs.msg import TFMessage

RELIABLE = QoSProfile(depth=100, reliability=ReliabilityPolicy.RELIABLE)
BEST_EFFORT = QoSProfile(depth=100, reliability=ReliabilityPolicy.BEST_EFFORT)
LATCHED = QoSProfile(
    depth=100,
    reliability=ReliabilityPolicy.RELIABLE,
    durability=DurabilityPolicy.TRANSIENT_LOCAL)

# トピック名: (型の名前, 型, 購読の QoS)
TOPICS = {
    '/odom': ('nav_msgs/msg/Odometry', Odometry, RELIABLE),
    '/cmd_vel': ('geometry_msgs/msg/Twist', Twist, RELIABLE),
    '/scan': ('sensor_msgs/msg/LaserScan', LaserScan, BEST_EFFORT),
    '/tf': ('tf2_msgs/msg/TFMessage', TFMessage, RELIABLE),
    '/tf_static': ('tf2_msgs/msg/TFMessage', TFMessage, LATCHED),
}


class BagRecorder(Node):
    """~/start で録り始め、~/stop で閉じる."""

    def __init__(self):
        super().__init__('bag_recorder')
        self.declare_parameter('output_dir', '/workspace/ros2_ws/bags')

        # writer が None の間は、録っていない。
        self.writer = None
        self.path = None
        self.counts = {}
        # Node も subscriptions という名前を使うので、別の名前にする。
        self.topic_subscriptions = []

        self.start_service = self.create_service(
            Trigger, '~/start', self.on_start)
        self.stop_service = self.create_service(
            Trigger, '~/stop', self.on_stop)

    def on_start(self, request, response):
        """録り始めて、保存先を答える."""
        if self.writer is not None:
            response.success = False
            response.message = f'already recording: {self.path}'
            return response
        try:
            self.start_recording()
        except (OSError, RuntimeError) as e:
            response.success = False
            response.message = f'cannot open: {e}'
            return response
        self.get_logger().info(f'start: {self.path}')
        response.success = True
        response.message = self.path
        return response

    def on_stop(self, request, response):
        """閉じて、保存先と件数を答える."""
        if self.writer is None:
            response.success = False
            response.message = 'not recording'
            return response
        self.stop_recording()
        response.success = True
        response.message = f'{self.path} {self.counts}'
        return response

    def start_recording(self):
        """保存先を開いてから、購読を始める."""
        output_dir = self.get_parameter('output_dir').value
        os.makedirs(output_dir, exist_ok=True)
        # フォルダの名前は人が見分けるためのものなので、実際の日時を使う。
        path = os.path.join(
            output_dir, datetime.now().strftime('%Y%m%d_%H%M%S'))

        writer = rosbag2_py.SequentialWriter()
        writer.open(
            rosbag2_py.StorageOptions(uri=path, storage_id='mcap'),
            rosbag2_py.ConverterOptions('cdr', 'cdr'))
        for i, (name, (type_name, _, qos)) in enumerate(TOPICS.items()):
            # 再生する側は、ここに書いた QoS で配る。書かないと VOLATILE になり、
            # /tf_static が TF を受け取る側に届かない。
            offered = []
            if qos is LATCHED:
                offered = [StorageQoS(1).transient_local()]
            writer.create_topic(rosbag2_py.TopicMetadata(
                id=i, name=name, type=type_name,
                serialization_format='cdr', offered_qos_profiles=offered))

        self.writer = writer
        self.path = path
        self.counts = dict.fromkeys(TOPICS, 0)
        # /tf_static は購読を始めたときに 1 回だけ届くので、ここで購読する。
        self.topic_subscriptions = [
            self.create_subscription(
                msg_type, name,
                # 既定値で name を固定しないと、全部が最後の名前になる。
                lambda data, name=name: self.on_message(name, data),
                qos, raw=True)
            for name, (_, msg_type, qos) in TOPICS.items()
        ]

    def on_message(self, name, data):
        """届いたバイト列を、ノードの時計の時刻を付けて書く."""
        if self.writer is None:
            return
        self.writer.write(name, data, self.get_clock().now().nanoseconds)
        self.counts[name] += 1

    def stop_recording(self):
        """録っていれば、購読をやめて bag を閉じる."""
        if self.writer is None:
            return
        for subscription in self.topic_subscriptions:
            self.destroy_subscription(subscription)
        self.topic_subscriptions = []
        # 閉じないと metadata.yaml が書かれず、読めない bag になる。
        self.writer.close()
        self.writer = None
        # Ctrl+C の後は通信が閉じていてログを出せないので、print を使う。
        print(f'stop: {self.path} {self.counts}', flush=True)


def main(args=None):
    rclpy.init(args=args)
    node = BagRecorder()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.stop_recording()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
