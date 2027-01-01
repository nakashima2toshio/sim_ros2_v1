"""P14: 亀 1 匹分のノードを起動する。どの亀かは、読み込む側の名前空間で決まる."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # speed:=2 のように整数で書かれても、小数として渡す。
    speed = ParameterValue(LaunchConfiguration('speed'), value_type=float)
    config = PathJoinSubstitution(
        [FindPackageShare('sim_bringup'), 'config', 'turtles.yaml'])

    return LaunchDescription([
        DeclareLaunchArgument(
            'speed', default_value='1.0', description='前に進む速さ'),
        Node(
            package='sim_nodes_py',
            executable='circle_driver',
            # 同じ名前があれば、後ろに書いたものが勝つ。
            parameters=[config, {'linear_speed': speed}],
        ),
        Node(package='sim_nodes_py', executable='pose_logger'),
    ])
