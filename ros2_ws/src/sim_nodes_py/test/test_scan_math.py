"""P21: scan_math の単体テスト。期待する値は、手順書の表から決めた."""

import math

import pytest
from sim_nodes_py.scan_math import decide, sector_min

INCREMENT = 2 * math.pi / 359
LEFT = math.pi / 2


def scan(**changes):
    """全部が 5.0 で、指定した番号だけ違う 360 個の値を作る."""
    ranges = [5.0] * 360
    for index, value in changes.items():
        ranges[int(index[1:])] = value
    return ranges


def look(ranges, center):
    """左右 30 度の幅で見る."""
    return sector_min(ranges, -math.pi, INCREMENT, 0.12, 10.0,
                      center, math.radians(30))


def test_front():
    ranges = scan(i180=0.7)
    assert look(ranges, 0.0) == 0.7
    assert look(ranges, LEFT) == 5.0


def test_left():
    ranges = scan(i270=0.6)
    assert look(ranges, LEFT) == 0.6
    assert look(ranges, -LEFT) == 5.0


def test_back_uses_both_ends():
    assert look(scan(i0=0.4, i359=0.3), math.pi) == 0.3
    assert look(scan(i0=0.3, i359=0.4), math.pi) == 0.3


def test_ignores_unusable_values():
    ranges = scan(i178=math.inf, i179=math.nan, i180=0.0, i181=0.11, i182=10.1)
    assert look(ranges, 0.0) == 5.0


def test_nothing_usable():
    assert look([math.inf] * 360, 0.0) == math.inf
    assert look([math.nan] * 360, 0.0) == math.inf


def test_scan_starting_at_front():
    # 正面から始まる別の LiDAR でも、番号ではなく角度で選ぶ。
    ranges = scan(i90=0.6)
    assert sector_min(ranges, 0.0, math.radians(1), 0.12, 10.0,
                      LEFT, math.radians(30)) == 0.6


@pytest.mark.parametrize('front, ratio', [
    (math.inf, 1.0),
    (1.0, 1.0),     # 停止距離の 2 倍
    (0.75, 0.5),
    (0.55, 0.2),    # 計算では 0.1 だが、下限で止まる
    (0.5, 0.2),     # ちょうど停止距離なら、まだ進む
])
def test_decide_forward(front, ratio):
    assert decide(front, 5.0, 5.0, 0.5, 0) == (pytest.approx(ratio), 0)


def test_decide_turns_to_open_side():
    assert decide(0.4, 2.0, 1.0, 0.5, 0) == (0.0, 1)
    assert decide(0.4, 1.0, 2.0, 0.5, 0) == (0.0, -1)


def test_decide_keeps_turning():
    # 右のほうが空いていても、左へ回っている途中なら左のまま。
    assert decide(0.4, 1.0, 2.0, 0.5, 1) == (0.0, 1)


def test_decide_hysteresis():
    assert decide(0.6, 2.0, 1.0, 0.5, 1) == (0.0, 1)
    assert decide(0.6, 2.0, 1.0, 0.5, 0) == (pytest.approx(0.2), 0)
    assert decide(0.66, 2.0, 1.0, 0.5, 1)[1] == 0
