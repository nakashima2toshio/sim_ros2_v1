"""P21: LiDAR の値から、動き方を決める計算。ROS 2 には依存しない."""

import math

# 遅くするときも、速さの割合はこれより小さくしない。
MIN_SPEED_RATIO = 0.2

# 回るのをやめるのは、前方が停止距離のこの倍率より開いたとき。
RELEASE_RATIO = 1.3


def sector_min(ranges, angle_min, angle_increment, range_min, range_max,
               center, half_width):
    """向き center の左右 half_width ずつの中で、いちばん近い距離を返す."""
    nearest = math.inf
    for i, distance in enumerate(ranges):
        # inf・nan・測れる範囲の外の値は、距離として使わない。
        if not math.isfinite(distance):
            continue
        if distance < range_min or distance > range_max:
            continue
        # 引き算だけだと、真後ろで +179 度と -179 度の差が 358 度になる。
        d = angle_min + i * angle_increment - center
        d = math.atan2(math.sin(d), math.cos(d))
        if abs(d) <= half_width:
            nearest = min(nearest, distance)
    return nearest


def decide(front, left, right, stop_distance, turning):
    """
    速さの割合（0.0〜1.0）と、回る向き（1 が左、-1 が右、0 は回らない）を返す.

    turning は、1 つ前に回っていた向き。
    """
    if turning != 0:
        # 回っている間は左右を比べ直さない。比べ直すと、角で首を振り続ける。
        if front <= stop_distance * RELEASE_RATIO:
            return 0.0, turning
    elif front < stop_distance:
        return 0.0, 1 if left >= right else -1

    # 停止距離と同じなら 0、2 倍なら 1 になる 1 次式。
    ratio = (front - stop_distance) / stop_distance
    return max(MIN_SPEED_RATIO, min(1.0, ratio)), 0
