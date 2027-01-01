"""P22: 画像から赤い物を見つけて、回る速さを決める計算。ROS 2 には依存しない."""

import math

import cv2

# 赤は色相の両端にまたがる。OpenCV の H は 0〜179。
RED_RANGES = (
    ((0, 100, 50), (10, 255, 255)),
    ((170, 100, 50), (179, 255, 255)),
)


def red_mask(image):
    """BGR の画像から、赤い画素だけが 255 の白黒画像を作る."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    low, high = (cv2.inRange(hsv, *limits) for limits in RED_RANGES)
    return cv2.bitwise_or(low, high)


def find_center(mask, min_area):
    """白い画素の重心 (x, y) を返す。min_area より少なければ None を返す."""
    moments = cv2.moments(mask, binaryImage=True)
    area = moments['m00']
    # 0 で割らないように、min_area が 0 でも 1 画素は要る。
    if area < max(min_area, 1):
        return None
    return moments['m10'] / area, moments['m01'] / area


def pixel_to_angle(x, width, fov):
    """画像の x の位置を、正面から見た角度（左がプラス）に直す."""
    focal_length = (width / 2) / math.tan(fov / 2)
    # 画像の x は右に増えるが、角度は左回りがプラスなので、逆に引く。
    return math.atan2(width / 2 - x, focal_length)


def turn_command(angle, gain, max_turn, tolerance):
    """角度に比例した角速度を返す。ほぼ向いていれば 0 を返す."""
    if abs(angle) < tolerance:
        return 0.0
    return max(-max_turn, min(max_turn, gain * angle))


def normalize_angle(angle):
    """角度を -π〜π に収める."""
    return math.atan2(math.sin(angle), math.cos(angle))
