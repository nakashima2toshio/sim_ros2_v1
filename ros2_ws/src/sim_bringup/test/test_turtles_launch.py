"""P18: turtles.launch.py を起動し、2 匹分のトピックが流れることを確かめる."""

import os
import unittest

from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import launch_testing
import launch_testing.actions
import launch_testing.markers
from launch_testing_ros import WaitForTopics
import pytest
from sim_interfaces.msg import TurtleStatus

# 届いた時点で終わるので、いつもこの秒数だけ待つわけではない。
TIMEOUT_SEC = 15.0


@pytest.mark.launch_test
@launch_testing.markers.keep_alive
def generate_test_description():
    path = os.path.join(
        get_package_share_directory('sim_bringup'),
        'launch', 'turtles.launch.py')
    return LaunchDescription([
        IncludeLaunchDescription(PythonLaunchDescriptionSource(path)),
        launch_testing.actions.ReadyToTest(),
    ])


class TestTurtles(unittest.TestCase):
    """起動したノードに、外から話しかけて確かめる."""

    def test_topics(self):
        topics = WaitForTopics(
            [
                ('/turtle1/cmd_vel', Twist),
                ('/turtle2/cmd_vel', Twist),
                ('/turtle1/status', TurtleStatus),
                ('/turtle2/status', TurtleStatus),
            ],
            timeout=TIMEOUT_SEC,
        )
        try:
            self.assertTrue(topics.wait(), topics.topics_not_received())
        finally:
            topics.shutdown()
