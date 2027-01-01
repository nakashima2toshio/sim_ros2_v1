"""P18: ノードから切り出した計算。ROS 2 には依存しない."""

import math

# x か y がこの範囲を出たら、壁に近いとみなす。
WALL_MIN = 1.0
WALL_MAX = 10.0

# 最初の位置（5.54, 5.54）から描き始めて、画面に収まる円の半径。
MAX_RADIUS = 2.5


def is_near_wall(x, y):
    """壁に近ければ True を返す."""
    return x < WALL_MIN or x > WALL_MAX or y < WALL_MIN or y > WALL_MAX


def is_circle_ok(linear, angular):
    """円の半径が MAX_RADIUS 以下なら True を返す."""
    # 半径は linear / angular。angular が 0 でも落ちないように、掛け算で比べる。
    return linear <= MAX_RADIUS * abs(angular)


def follow_command(x, y):
    """自分から見た相手の位置から、前進と回転の速さの組を返す."""
    linear = 0.5 * math.hypot(x, y)
    angular = 1.0 * math.atan2(y, x)
    return linear, angular
