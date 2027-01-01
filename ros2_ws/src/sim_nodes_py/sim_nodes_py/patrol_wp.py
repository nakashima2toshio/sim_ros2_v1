"""P26: followWaypoints で、地点の一覧をまとめて頼むプログラム."""

from nav2_simple_commander.robot_navigator import BasicNavigator
import rclpy
from rclpy.signals import SignalHandlerOptions
from sim_nodes_py.patrol import cancel, make_pose, wait_for_nav2

# x、y、向き（度）。2 つ目は、わざと地図の外にしてある。
WAYPOINTS = [
    (0.0, -2.0, 0.0),
    (5.0, 5.0, 0.0),
    (0.0, 0.0, 0.0),
]


def follow(navigator):
    """まとめて頼み、行けなかった地点を最後に出す."""
    logger = navigator.get_logger()
    poses = [make_pose(navigator, *waypoint) for waypoint in WAYPOINTS]
    if not navigator.followWaypoints(poses):
        logger.error('断られた')
        return

    current = None
    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        if feedback is not None and feedback.current_waypoint != current:
            current = feedback.current_waypoint
            logger.info(f'current_waypoint={current}')

    # 行けない地点があっても SUCCEEDED になるので、missed も見る。
    result = navigator.result_future.result().result
    missed = [(w.index, w.error_code) for w in result.missed_waypoints]
    logger.info(f'{navigator.getResult()} missed={missed}')


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    navigator = BasicNavigator('patrol_wp')
    try:
        wait_for_nav2(navigator)
        follow(navigator)
    except KeyboardInterrupt:
        # 忘れると、残りの地点も最後まで回ってしまう。
        cancel(navigator)
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
