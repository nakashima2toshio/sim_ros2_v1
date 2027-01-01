"""P14: turtlesim と、亀 1 匹か 2 匹分のノードをまとめて起動する."""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    GroupAction,
    IncludeLaunchDescription,
)
from launch.conditions import IfCondition
from launch.substitutions import (
    EqualsSubstitution,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node, PushRosNamespace
from launch_ros.substitutions import FindPackageShare


def one_turtle(name, condition=None):
    """1 匹分の launch を、その亀の名前空間の中で読み込む."""
    path = PathJoinSubstitution(
        [FindPackageShare('sim_bringup'), 'launch', 'one_turtle.launch.py'])
    # くくらないと、次の亀の名前空間がこの亀の中に入ってしまう。
    return GroupAction(
        [
            PushRosNamespace(name),
            IncludeLaunchDescription(
                path,
                launch_arguments={
                    'speed': LaunchConfiguration('speed'),
                }.items(),
            ),
        ],
        condition=condition,
    )


def generate_launch_description():
    two_turtles = IfCondition(
        EqualsSubstitution(LaunchConfiguration('num_turtles'), '2'))

    return LaunchDescription([
        DeclareLaunchArgument(
            'speed', default_value='1.0', description='前に進む速さ'),
        DeclareLaunchArgument(
            'num_turtles', default_value='2', choices=['1', '2'],
            description='動かす亀の数'),
        Node(package='turtlesim', executable='turtlesim_node'),
        one_turtle('turtle1'),
        Node(
            package='sim_nodes_py',
            executable='spawn_client',
            condition=two_turtles,
        ),
        Node(
            package='sim_nodes_py',
            executable='distance_server',
            condition=two_turtles,
        ),
        one_turtle('turtle2', condition=two_turtles),
    ])
