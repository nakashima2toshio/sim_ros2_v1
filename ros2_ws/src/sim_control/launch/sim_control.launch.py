"""P23: Gazebo に置いたロボットを、ros2_control で動かす."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import (
    Command,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node, SetParameter
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def gazebo(options, condition):
    """選んだワールドで Gazebo を起動する."""
    # ファイル名だけを渡すと、Gazebo に付いている見本の empty.sdf が開いてしまう。
    world = PathJoinSubstitution([
        FindPackageShare('sim_gazebo'),
        'worlds',
        [LaunchConfiguration('world'), '.sdf'],
    ])
    return IncludeLaunchDescription(
        PathJoinSubstitution(
            [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py']),
        launch_arguments={
            'gz_args': [options, world],
            # Gazebo を閉じたら、ほかのノードも止める。
            'on_exit_shutdown': 'true',
        }.items(),
        condition=condition,
    )


def spawner(controller, *options):
    """controller_manager に、コントローラを読み込んで動かすように頼む."""
    return Node(
        package='controller_manager',
        executable='spawner',
        arguments=[controller, *options],
    )


def generate_launch_description():
    gui = LaunchConfiguration('gui')
    model = PathJoinSubstitution([
        FindPackageShare('sim_description'), 'urdf', 'sim_robot.urdf.xacro'])
    robot_description = ParameterValue(
        Command(['xacro ', model, ' use_ros2_control:=true']), value_type=str)
    bridge_config = PathJoinSubstitution(
        [FindPackageShare('sim_control'), 'config', 'bridge.yaml'])

    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value='empty',
            description='sim_gazebo のワールド（empty・room・maze）'),
        DeclareLaunchArgument(
            'gui', default_value='true',
            description='false にすると、画面を出さずに動かす'),
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='true にすると、Gazebo の時刻で動く'),
        # これより後に起動するノード全部に効く。
        SetParameter(
            name='use_sim_time', value=LaunchConfiguration('use_sim_time')),

        # -r は、起動したらすぐに時間を進める。-s は、画面を出さない。
        gazebo('-r ', IfCondition(gui)),
        gazebo('-r -s ', UnlessCondition(gui)),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='ros_gz_sim',
            executable='create',
            # 地面にめり込んだ状態で始まらないように、少し浮かせて置く。
            arguments=['-topic', 'robot_description',
                       '-name', 'sim_robot', '-z', '0.05'],
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            parameters=[{'config_file': bridge_config}],
        ),
        spawner('joint_state_broadcaster'),
        # コントローラは Gazebo の中で動くので、ここの remappings は効かない。
        # 「動かすときに、この付け替えをして」と、頼むときに伝える。
        spawner(
            'diff_drive_controller', '--controller-ros-args',
            '-r ~/cmd_vel:=/cmd_vel -r ~/odom:=/odom'),
    ])
