"""P25: 保存した地図の上で Nav2 を動かす。シミュレータは別に起動する."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare('sim_navigation')
    nav2_launch = PathJoinSubstitution(
        [FindPackageShare('nav2_bringup'), 'launch'])

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=PathJoinSubstitution([share, 'maps', 'maze.yaml']),
            description='使う地図の .yaml のパス'),
        DeclareLaunchArgument(
            'rviz', default_value='true',
            description='false にすると、RViz2 を出さない'),
        IncludeLaunchDescription(
            PathJoinSubstitution([nav2_launch, 'bringup_launch.py']),
            launch_arguments={
                'map': LaunchConfiguration('map'),
                'params_file': PathJoinSubstitution(
                    [share, 'config', 'nav2_params.yaml']),
                # どちらも既定は false。渡し忘れると、時計が揃わない。
                'use_sim_time': 'true',
            }.items(),
        ),
        IncludeLaunchDescription(
            PathJoinSubstitution([nav2_launch, 'rviz_launch.py']),
            launch_arguments={'use_sim_time': 'true'}.items(),
            condition=IfCondition(LaunchConfiguration('rviz')),
        ),
    ])
