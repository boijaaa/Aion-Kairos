"""Draw the paired changes from the saved table with matplotlib and a Japanese font."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def main():
    with (HERE / 'results' / 'pairs.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    a, q, d = ([float(r[k + '_pct']) for r in rows] for k in 'AQD')
    x = [i - j for i, j in zip(a, q)]
    y = [i - j for i, j in zip(q, d)]
    plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 10, 'text.color': '#172f43',
                         'axes.labelcolor': '#254863', 'xtick.color': '#37556a', 'ytick.color': '#37556a'})
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.6, 4.3), gridspec_kw={'width_ratios': [1, 1.27]})
    fig.subplots_adjust(left=.065, right=.97, top=.76, bottom=.19, wspace=.28)
    fig.text(.065, .904, '別解を質問選びに使うと、どれだけ誤りが減るか', fontsize=16, weight='bold')
    fig.text(.065, .835, '質問18回  /  見る順番400組  /  各組で同じ初期条件を比較', color='#506c7c')
    for ax in (left, right):
        ax.set_axisbelow(True)
        ax.grid(axis='x', color='#e0e8ed', lw=.75)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0)
    left.set(xlim=(0, 8), ylim=(-.5, 2.65), yticks=[], xlabel='最終誤り率の平均（%）')
    for i, (k, name, nums, color) in enumerate([('A', '通常', a, '#667f93'), ('Q', '質問だけに利用', q, '#038678'),
                                               ('D', '別解を保持して聞く', d, '#235790')]):
        left.barh(2-i, mean(nums), color=color, height=.39)
        left.text(0, 2.32-i, f'{k}   {name}', weight='bold')
        left.text(mean(nums)+.13, 2-i, f'{mean(nums):.4f}', va='center', weight='bold', color=color)
    right.grid(axis='y', color='#e0e8ed', lw=.75)
    right.set(xlim=(-.32, 8.6), ylim=(-.03, 1.52), xlabel='質問選びでの改善幅  A − Q（ポイント）',
              ylabel='別解を持つ追加改善幅  Q − D（ポイント）')
    right.axvline(0, color='#8398a7', lw=.9)
    right.axhline(0, color='#8398a7', lw=.9)
    right.scatter(x, y, c='#038678', alpha=.5, s=15, linewidths=0)
    i = x.index(min(x))
    right.scatter(x[i], y[i], s=30, c='#bd5226', zorder=3)
    right.annotate('Qが悪化した1組\nID ' + rows[i]['pair'], xy=(x[i], y[i]), xytext=(.55, 1.12),
                   fontsize=9, color='#a9421c', arrowprops={'arrowstyle': '-', 'color': '#bd5226'})
    fig.savefig(HERE / 'comparison.png', dpi=170)


if __name__ == '__main__':
    main()
