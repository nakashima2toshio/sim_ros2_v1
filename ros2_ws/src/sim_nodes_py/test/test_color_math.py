"""P22: color_math の単体テスト。手で作った画像を使う."""

import math

import numpy as np
import pytest
from sim_nodes_py.color_math import (
    find_center,
    normalize_angle,
    pixel_to_angle,
    red_mask,
    turn_command,
)

FOV = 1.047


def picture(color=None):
    """灰色の画像を作る。color を渡すと、その色の四角を塗る."""
    image = np.full((240, 320, 3), 200, np.uint8)
    if color is not None:
        image[100:140, 200:240] = color
    return image


def test_gray_has_no_red():
    assert find_center(red_mask(picture()), 50) is None


@pytest.mark.parametrize('color', [
    (0, 0, 200),    # H は 0
    (20, 0, 200),   # H は 177
])
def test_red_square(color):
    mask = red_mask(picture(color))
    assert mask.shape == (240, 320)
    assert set(np.unique(mask)) == {0, 255}
    assert find_center(mask, 50) == pytest.approx((219.5, 119.5))


def test_blue_square():
    assert find_center(red_mask(picture((200, 0, 0))), 50) is None


def test_min_area():
    mask = red_mask(picture((0, 0, 200)))    # 1600 画素
    assert find_center(mask, 1600) is not None
    assert find_center(mask, 1601) is None
    assert find_center(np.zeros((240, 320), np.uint8), 0) is None


@pytest.mark.parametrize('x, angle', [
    (0, 0.5235), (160, 0.0), (320, -0.5235),
])
def test_pixel_to_angle(x, angle):
    assert pixel_to_angle(x, 320, FOV) == pytest.approx(angle)


@pytest.mark.parametrize('angle, expected', [
    (0.3, 0.3),
    (-0.3, -0.3),
    (2.0, 0.6),      # 最大で頭打ち
    (-2.0, -0.6),
    (0.04, 0.0),     # 誤差の内側
    (-0.04, 0.0),
])
def test_turn_command(angle, expected):
    assert turn_command(angle, 1.0, 0.6, 0.05) == pytest.approx(expected)


def test_normalize_angle():
    assert normalize_angle(6.0) == pytest.approx(6.0 - 2 * math.pi)
    assert normalize_angle(-6.0) == pytest.approx(2 * math.pi - 6.0)
