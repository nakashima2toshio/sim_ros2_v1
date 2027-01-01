"""P06・P09: 亀に円を描かせるノード。速さはパラメータで変えられる."""

from geometry_msgs.msg import Twist
from rcl_interfaces.msg import (
    FloatingPointRange,
    ParameterDescriptor,
    SetParametersResult,
)
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

# 最初の位置（5.54, 5.54）から描き始めて、画面に収まる円の半径。
MAX_RADIUS = 2.5


class CircleDriver(Node):
    """前進と回転の指令を 0.5 秒ごとに送る."""

    def __init__(self):
        super().__init__('circle_driver')

        self.declare_parameter(
            'linear_speed',
            2.0,
            ParameterDescriptor(
                description='Forward speed',
                floating_point_range=[
                    FloatingPointRange(from_value=0.0, to_value=3.0),
                ],
            ),
        )
        self.declare_parameter(
            'angular_speed',
            1.0,
            ParameterDescriptor(
                description='Turning speed [rad/s]. Negative values turn right',
                floating_point_range=[
                    FloatingPointRange(from_value=-3.0, to_value=3.0),
                ],
            ),
        )
        # 宣言のときにも呼ばれるので、2 つとも宣言した後に渡す。
        self.add_on_set_parameters_callback(self.check_parameters)

        self.publisher = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.timer = self.create_timer(0.5, self.send_command)

    def send_command(self):
        """いまのパラメータの値で、指令を 1 つ送る."""
        # 毎回読む。__init__ で読んでおくと、後から変えた値が動きに出ない。
        msg = Twist()
        msg.linear.x = self.get_parameter('linear_speed').value
        msg.angular.z = self.get_parameter('angular_speed').value
        self.publisher.publish(msg)

    def check_parameters(self, params):
        """変えた後の円が画面に収まるかどうかを答える."""
        # get_parameter() で分かるのは変わる前の値なので、届いた値で上書きする。
        linear = self.get_parameter('linear_speed').value
        angular = self.get_parameter('angular_speed').value
        for param in params:
            if param.name == 'linear_speed':
                linear = param.value
            elif param.name == 'angular_speed':
                angular = param.value

        # 半径は linear / angular。angular が 0 でも落ちないように、掛け算で比べる。
        if linear > MAX_RADIUS * abs(angular):
            return SetParametersResult(
                successful=False,
                reason=f'radius must be {MAX_RADIUS} or less',
            )

        self.get_logger().info(f'accepted: linear={linear} angular={angular}')
        return SetParametersResult(successful=True)


def main(args=None):
    rclpy.init(args=args)
    node = CircleDriver()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
