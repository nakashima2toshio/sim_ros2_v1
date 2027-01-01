"""P27: bag から、走行の軌跡・速度の図と、平均速度を出す.

使い方: uv run python -m tools.report --bag ros2_ws/bags/日時 --out out/run01
"""

import argparse
from pathlib import Path

import matplotlib
import numpy as np

from tools.bag_reader import read_cmd_vel, read_odom

# 画面を開かずに、ファイルに保存するだけにする。pyplot より前に決める。
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402


def path_length(odom):
    """走った距離（m）。となり合う点の間の長さを足す."""
    return float(np.hypot(odom['x'].diff(), odom['y'].diff()).sum())


def total_time(odom):
    """記録の始めから終わりまでの時間（秒）."""
    return float(odom['t'].diff().sum())


def moving_time(odom, threshold=0.01):
    """前後の速さが threshold より大きかった時間（秒）."""
    return float(odom['t'].diff()[odom['v'].abs() > threshold].sum())


def average_speed(odom):
    """距離を、全体の時間で割った速さ（m/s）."""
    time = total_time(odom)
    return path_length(odom) / time if time > 0 else 0.0


def moving_speed(odom, threshold=0.01):
    """距離を、動いていた時間で割った速さ（m/s）."""
    time = moving_time(odom, threshold)
    return path_length(odom) / time if time > 0 else 0.0


def plot_path(odom, file):
    """軌跡を描く."""
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot(odom['x'], odom['y'])
    ax.plot(odom['x'].iloc[0], odom['y'].iloc[0], 'go', label='start')
    ax.plot(odom['x'].iloc[-1], odom['y'].iloc[-1], 'r^', label='end')
    # 縮尺を揃えないと、丸く曲がった所がつぶれて見える。
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title('path from /odom')
    ax.grid(True)
    ax.legend()
    fig.savefig(file)
    plt.close(fig)


def plot_speed(odom, cmd_vel, file):
    """指令の速さと、実際の速さを重ねて描く."""
    # /cmd_vel には header が無いので、両方が持つ記録時刻を横軸にする。
    start = odom['t'].iloc[0]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
    for ax, column, label in zip(
            axes, ['v', 'w'], ['forward [m/s]', 'turning [rad/s]']):
        # ほとんど重なるので、下になるほうを太くする。
        ax.plot(cmd_vel['t'] - start, cmd_vel[column],
                linewidth=5, alpha=0.4, label='/cmd_vel')
        ax.plot(odom['t'] - start, odom[column], label='/odom')
        ax.set_ylabel(label)
        ax.grid(True)
        ax.legend()
    axes[-1].set_xlabel('time from the start of the record [s]')
    fig.savefig(file)
    plt.close(fig)


def main():
    """引数を読み、図を保存して、数値を画面に出す."""
    parser = argparse.ArgumentParser(description='bag から図と平均速度を出す')
    parser.add_argument('--bag', required=True, help='bag のフォルダ')
    parser.add_argument('--out', required=True, help='図を保存するフォルダ')
    args = parser.parse_args()

    odom = read_odom(args.bag)
    if odom.empty:
        parser.error(f'{args.bag} に /odom が 1 件も入っていません')
    cmd_vel = read_cmd_vel(args.bag)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plot_path(odom, out / 'path.png')
    plot_speed(odom, cmd_vel, out / 'speed.png')

    print(f'距離: {path_length(odom):.2f} m')
    print(f'全体の時間: {total_time(odom):.1f} s')
    print(f'動いていた時間: {moving_time(odom):.1f} s')
    print(f'平均速度（距離 ÷ 全体の時間）: {average_speed(odom):.3f} m/s')
    print(f'平均速度（距離 ÷ 動いていた時間）: {moving_speed(odom):.3f} m/s')
    print(f'図: {out}/path.png, {out}/speed.png')


if __name__ == '__main__':
    main()
