"""P18: turtle_math の単体テスト。期待する値は、条件の表から決めた."""

import math

import pytest
from sim_nodes_py.turtle_math import follow_command, is_circle_ok, is_near_wall


@pytest.mark.parametrize('x, y, expected', [
    (5.5, 5.5, False),   # 真ん中
    (0.9, 5.5, True),    # 左
    (10.1, 5.5, True),   # 右
    (5.5, 0.9, True),    # 下
    (5.5, 10.1, True),   # 上
    (1.0, 5.5, False),   # ここから下は境目
    (10.0, 5.5, False),
    (5.5, 1.0, False),
    (5.5, 10.0, False),
])
def test_is_near_wall(x, y, expected):
    assert is_near_wall(x, y) is expected


@pytest.mark.parametrize('linear, angular, expected', [
    (2.5, 1.0, True),    # 半径がちょうど 2.5
    (3.0, 1.0, False),
    (2.5, -1.0, True),   # 右回りでも、半径の大きさで決まる
    (3.0, -1.0, False),
    (0.0, 0.0, True),    # 止まっている
    (1.0, 0.0, False),   # まっすぐ進む
])
def test_is_circle_ok(linear, angular, expected):
    assert is_circle_ok(linear, angular) is expected


def test_follow_ahead():
    linear, angular = follow_command(2.0, 0.0)
    assert linear > 0.0
    assert angular == pytest.approx(0.0)


def test_follow_left():
    linear, angular = follow_command(1.0, 1.0)
    assert linear > 0.0
    assert angular == pytest.approx(math.pi / 4)


def test_follow_right():
    linear, angular = follow_command(1.0, -1.0)
    assert linear > 0.0
    assert angular == pytest.approx(-math.pi / 4)


def test_follow_same_place():
    assert follow_command(0.0, 0.0) == pytest.approx((0.0, 0.0))
