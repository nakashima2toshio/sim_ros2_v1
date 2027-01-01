"""P24: slam_toolbox で地図を作る。シミュレータは別に起動する."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='true にすると、Gazebo の時刻で動く'),
        # slam_toolbox はライフサイクルノードで、起動しただけでは動かない。
        # active にするところまで行う、付属の launch を取り込む。
        IncludeLaunchDescription(
            PathJoinSubstitution([
                FindPackageShare('slam_toolbox'),
                'launch', 'online_async_launch.py']),
            launch_arguments={
                'slam_params_file': PathJoinSubstitution([
                    FindPackageShare('sim_navigation'),
                    'config', 'slam.yaml']),
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }.items(),
        ),
    ])
