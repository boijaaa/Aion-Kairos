"""Draw observer.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, TEAL, GREY = '#C4391D', '#2A5CAA', '#14746F', '#6B6B6B'


def rows(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def col(table, name):
    return [float(r[name]) for r in table]


fig, (a, b, c) = plt.subplots(3, 1, figsize=(4.6, 10.6), layout='constrained')
s, p, n = rows('survival'), rows('present'), rows('noticing')
a.plot(range(17), col(s, 'another_path_pct'), '-o', color=TEAL, ms=4.5, lw=2.4)
a.plot(range(17), col(s, 'one_path_pct'), '--s', color=GREY, ms=4, lw=1.7)
a.text(5.2, 74, 'もう一本の道がある', color=TEAL, size=12)
a.text(.35, 17, '道が一本だけ', color=GREY, size=12)
a.set_title('結末が一度も変わっていない割合')
right = {k: [float(r['a_right_of_32']) for r in p if r['condition'] == k] for k in ('knows_how_it_moves', 'stay', 'asks_nothing')}
b.plot(range(6), right['knows_how_it_moves'], ':^', color=GREY, ms=5.5, lw=1.8)
b.plot(range(6), right['stay'], '-o', color=BLUE, ms=5, lw=2.4)
b.axhline(right['asks_nothing'][0], color='#9A9A9A', lw=1.3, ls=(0, (6, 3)), zorder=0)
b.text(1.42, 29.9, '動き方を\n知っている人', color=GREY, ha='right', va='center', size=12)
b.text(2.75, 25.3, '二人とも覚えている', color=BLUE, size=12)
b.text(5.2, 21.75, '何も聞かない人 23.0', color=GREY, ha='right', size=12)
b.set(ylabel='32問のうち', xlabel='世界線が何秒ごとに動くか', ylim=(21, 33), yticks=range(22, 33, 2), xlim=(-.3, 5.6))
b.set_xticks(range(6), ['1', '2', '4', '8', '16', '動かない'])
b.set_title('今の世界を正しく言えた数')
c.plot(range(1, 17), col(n, 'only_a_remembers_pct'), '-o', color=RED, ms=5, lw=2.4)
c.plot(range(1, 17), col(n, 'both_remember_pct'), '-s', color=BLUE, ms=4.5, lw=2)
c.plot(range(1, 17), [0] * 16, color='#9A9A9A', lw=1.6, zorder=0)
c.text(4.4, 64, 'Aだけが\n覚えている', color=RED, ha='right', va='center', size=12)
c.text(11.2, 40, '二人とも\n覚えている', color=BLUE, va='center', size=12)
c.text(16.4, 4.5, '記憶が書き換わる人', color=GREY, ha='right', size=12)
c.set_title('世界線が変わったと分かった割合')
for ax in (a, c):
    ax.set(ylabel='%', xlabel='たった秒数(1秒ごとに動く)', xticks=range(0, 17, 4), yticks=range(0, 101, 25), ylim=(-3, 106), xlim=(-.6, 16.6))
for ax in (a, b, c):
    ax.grid(axis='y', color='#E6E6E6', lw=.7)
    ax.set_axisbelow(True)
fig.savefig(HERE / 'observer.png')
