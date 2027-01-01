"""P16: ロボットのモデルを RViz2 に映し、スライダーで車輪を回す."""

from launch import LaunchDescription
from launch.substitutions import Command, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    share = FindPackageShare('sim_description')
    model = PathJoinSubstitution([share, 'urdf', 'sim_robot.urdf.xacro'])
    rviz_config = PathJoinSubstitution([share, 'rviz', 'sim_robot.rviz'])
    # 'xacro ' の最後の空白が無いと、コマンドとパスが 1 つの名前になってしまう。
    robot_description = ParameterValue(
        Command(['xacro ', model]), value_type=str)

    return LaunchDescription([
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
        ),
    ])
