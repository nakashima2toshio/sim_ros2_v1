"""P27: bag（MCAP）を読んで表にする。ROS 2 は要らない."""

from pathlib import Path

from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
import pandas as pd


def find_mcap(path):
    """bag のフォルダの中の .mcap を、名前の順に返す."""
    files = sorted(Path(path).glob('*.mcap'))
    if not files:
        raise FileNotFoundError(f'no .mcap in {path}')
    return files


def read_messages(path, topic):
    """記録時刻（秒）とメッセージの組を、1 件ずつ返す."""
    for file in find_mcap(path):
        with open(file, 'rb') as stream:
            # MCAP は型の定義を中に持つので、メッセージのパッケージは要らない。
            reader = make_reader(stream, decoder_factories=[DecoderFactory()])
            for _, _, message, ros_msg in reader.iter_decoded_messages(
                    topics=[topic]):
                yield message.log_time / 1e9, ros_msg


def read_odom(path):
    """/odom を表にする。t は記録時刻、stamp は header の時刻（どちらも秒）."""
    rows = []
    for t, msg in read_messages(path, '/odom'):
        stamp = msg.header.stamp.sec + msg.header.stamp.nanosec / 1e9
        position = msg.pose.pose.position
        twist = msg.twist.twist
        rows.append(
            (t, stamp, position.x, position.y, twist.linear.x, twist.angular.z))
    return pd.DataFrame(rows, columns=['t', 'stamp', 'x', 'y', 'v', 'w'])


def read_cmd_vel(path):
    """/cmd_vel を表にする。header が無いので、時刻は記録時刻だけ."""
    rows = [
        (t, msg.linear.x, msg.angular.z)
        for t, msg in read_messages(path, '/cmd_vel')
    ]
    return pd.DataFrame(rows, columns=['t', 'v', 'w'])
