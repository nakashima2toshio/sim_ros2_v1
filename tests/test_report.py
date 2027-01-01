"""P27: report の計算のテスト。手で作った小さな表を使う."""

import pandas as pd
import pytest

from tools.report import average_speed, moving_speed, path_length


def table(t, x, y, v):
    """/odom の表のうち、計算に使う列だけを作る."""
    return pd.DataFrame({'t': t, 'x': x, 'y': y, 'v': v})


def test_square():
    odom = table([0, 1, 2, 3, 4], [0, 1, 1, 0, 0], [0, 0, 1, 1, 0], [1] * 5)
    assert path_length(odom) == pytest.approx(4.0)


def test_run_and_stop():
    # 1 m/s で 2 秒走り、2 秒止まる。
    odom = table([0, 1, 2, 3, 4], [0, 1, 2, 2, 2], [0] * 5, [1, 1, 1, 0, 0])
    assert average_speed(odom) == pytest.approx(0.5)
    assert moving_speed(odom) == pytest.approx(1.0)


def test_backward_is_moving():
    odom = table([0, 1, 2], [0, -1, -2], [0] * 3, [-1] * 3)
    assert moving_speed(odom) == pytest.approx(1.0)


@pytest.mark.parametrize('count', [0, 1])
def test_too_few_points(count):
    odom = table([5.0] * count, [1.0] * count, [1.0] * count, [1.0] * count)
    assert path_length(odom) == 0.0
    assert average_speed(odom) == 0.0
    assert moving_speed(odom) == 0.0


def test_never_moved():
    odom = table([0, 1, 2], [0] * 3, [0] * 3, [0] * 3)
    assert average_speed(odom) == 0.0
    assert moving_speed(odom) == 0.0
