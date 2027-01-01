"""P28: 平面の上の位置と向きの計算。通信も FastAPI も出てこない."""

import math


def yaw_from_quaternion(q):
    """四元数（x・y・z・w の辞書）から、上から見た向きを出す."""
    return math.atan2(
        2 * (q['w'] * q['z'] + q['x'] * q['y']),
        1 - 2 * (q['y'] ** 2 + q['z'] ** 2))


def quaternion_from_yaw(yaw):
    """向きを四元数にする。平面の上なので、x と y は 0 になる."""
    return {'z': math.sin(yaw / 2), 'w': math.cos(yaw / 2)}


def compose(a, b):
    """(x, y, yaw) を 2 つ重ねる。a が map → odom、b が odom → base_footprint."""
    ax, ay, a_yaw = a
    bx, by, b_yaw = b
    yaw = a_yaw + b_yaw
    return (
        ax + math.cos(a_yaw) * bx - math.sin(a_yaw) * by,
        ay + math.sin(a_yaw) * bx + math.cos(a_yaw) * by,
        math.atan2(math.sin(yaw), math.cos(yaw)),
    )
