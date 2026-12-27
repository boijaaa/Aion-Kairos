"""Draw polisher.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY = '#C4391D', '#2A5CAA', '#6B6B6B'


def rows(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def draw(ax, setting, column, style, color):
    r = [r for r in rows('course') if r['setting'] == setting and r[column]]
    ax.plot([int(x['acceptance']) for x in r], [float(x[column]) for x in r], style, color=color, lw=2.4, ms=5)


fig, (a, b, c) = plt.subplots(3, 1, figsize=(4.56, 10.6), layout='constrained')
draw(a, 'polishes', 'first_try_accepted_pct', '-', RED)
draw(a, 'probes', 'first_try_accepted_pct', '--', BLUE)
a.text(1.3, 103, '当てにいくB', color=RED, size=12)
a.text(9.6, 72, '確かめにいくB', color=BLUE, size=12)
a.set(title='一回目で承認された割合', ylabel='%', ylim=(46, 111), yticks=(50, 75, 100))
draw(b, 'polishes', 'recovered_pct', '-o', RED)
draw(b, 'probes', 'recovered_pct', '--s', BLUE)
b.axhline(float(rows('limit')[0]['recoverable_at_all_pct']), color='#9A9A9A', lw=1.3, ls=(0, (6, 3)), zorder=0)
b.text(39.5, 83, 'どう選んでも、ここが上限', color=GREY, ha='right', size=12)
b.text(22.5, 29, '確かめにいくB', color=BLUE, size=12)
b.text(22.5, 6, '当てにいくB', color=RED, size=12)
b.set(title='Aの規則を復元できた割合', ylabel='%', ylim=(-3, 106), yticks=range(0, 101, 25))
draw(c, 'habit_polishes', 'refusals_so_far', '-', RED)
draw(c, 'habit_random', 'refusals_so_far', ':', GREY)
draw(c, 'habit_probes_wide', 'refusals_so_far', '--', BLUE)
c.text(22, 22, '決まった好みとして\n学ぶB', color=RED, ha='right', va='center', size=12)
c.text(27.5, 10.3, 'でたらめなB', color=GREY, size=12)
c.text(39.5, 4.2, '動き方の規則を確かめるB', color=BLUE, ha='right', size=12)
c.set(title='戻る手と癖を拒否するAに拒否された回数', ylabel='回', ylim=(-1, 32), yticks=range(0, 31, 10))
for ax in (a, b, c):
    ax.set(xlabel='承認された回数', xlim=(0, 41), xticks=(1, 10, 20, 30, 40))
    ax.grid(axis='y', color='#E6E6E6', lw=.7)
    ax.set_axisbelow(True)
fig.savefig(HERE / 'polisher.png')
