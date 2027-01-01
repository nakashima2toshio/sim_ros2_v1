"""P27: bag_reader のテスト。小さな bag を、その場で作って読む."""

from mcap_ros2.writer import Writer
import pytest

from tools.bag_reader import read_cmd_vel, read_odom

TWIST = """geometry_msgs/Vector3 linear
geometry_msgs/Vector3 angular
================================================================================
MSG: geometry_msgs/Vector3
float64 x
float64 y
float64 z
"""


@pytest.fixture
def bag(tmp_path):
    """/cmd_vel が 1 件だけ入った bag."""
    with open(tmp_path / 'test_0.mcap', 'wb') as stream:
        writer = Writer(stream)
        schema = writer.register_msgdef('geometry_msgs/msg/Twist', TWIST)
        writer.write_message(
            topic='/cmd_vel', schema=schema,
            message={'linear': {'x': 0.2, 'y': 0.0, 'z': 0.0},
                     'angular': {'x': 0.0, 'y': 0.0, 'z': -0.5}},
            log_time=18_500_000_000, publish_time=18_500_000_000)
        writer.finish()
    return tmp_path


def test_cmd_vel(bag):
    table = read_cmd_vel(bag)
    assert list(table.columns) == ['t', 'v', 'w']
    assert table.values.tolist() == [[18.5, 0.2, -0.5]]


def test_missing_topic_keeps_columns(bag):
    table = read_odom(bag)
    assert table.empty
    assert list(table.columns) == ['t', 'stamp', 'x', 'y', 'v', 'w']


def test_no_mcap(tmp_path):
    with pytest.raises(FileNotFoundError, match='no .mcap in'):
        read_odom(tmp_path)
