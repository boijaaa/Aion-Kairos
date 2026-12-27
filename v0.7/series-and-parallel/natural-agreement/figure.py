"""Draw natural.png from results/pairs.csv and results/course.csv. Needs matplotlib and a Japanese font."""
import csv
import random
from pathlib import Path
from statistics import mean, median
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
COLOR = {'A': '#6B6B6B', 'B': '#7FA8D9', 'C': '#3E78BF', 'D': '#123F7D', 'E': '#C4391D', 'F': '#E3A72F'}
NAME = {'A': 'A\n通常', 'B': 'B\n前半で\n再分岐', 'C': 'C\n後半で\n再分岐', 'D': 'D\n両方で\n再分岐', 'E': 'E\n強制+\n再分岐', 'F': 'F\n強制\nだけ'}


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


pairs = {k: [float(r[k]) for r in table('pairs')] for k in COLOR}
place = {'hand 6': 0, 'middle 1 question': 1, 'middle 1 AB': 2, 'middle 2 question': 9, 'middle 2 AB': 10, 'last AB': 15}
place.update({f'hand {i}': i - (4 if i < 13 else 2) for i in range(7, 17)})
course = {k: {} for k in COLOR}
for r in table('course'):
    if r['what'] in place:
        course[r['condition']][place[r['what']]] = float(r['both_wrong'])
line = {k: [v[max(i for i in v if i <= x)] for x in range(16)] for k, v in course.items()}

fig, (a, b, c) = plt.subplots(3, 1, figsize=(4.56, 11.6), layout='constrained', gridspec_kw=dict(height_ratios=[1, 1.35, 1.2]))
fig.get_layout_engine().set(h_pad=.09)
for i, k in enumerate(COLOR):
    v = mean(pairs[k])
    a.bar(i, v, .7, color=COLOR[k], hatch='///' if k in 'EF' else '', edgecolor='white', linewidth=0)
    a.text(i, v + .18, f'{v:.1f}', ha='center', size=12)
a.set(title='最終誤り率(質問はどれも18回)', ylabel='%', ylim=(0, 10), yticks=(0, 5, 10))
a.set_xticks(range(6), list(NAME.values()))

for x in (1, 9):
    b.axvspan(x - .4, x + 1.4, color='#EFECE6', lw=0, zorder=0)
style = {'F': (':', '', 2.6), 'A': ('--', '', 2), 'B': ('-', '', 2), 'E': ('-', 's', 2.2), 'C': ('--', '', 2.2), 'D': ('-', 'o', 2.6)}
for z, (k, (dash, mark, width)) in enumerate(style.items()):
    b.plot(line[k], color=COLOR[k], ls=dash, marker=mark, ms=4, lw=width, zorder=3 + z)
for k, y in {'F': .385, 'A': .292, 'B': .226, 'E': .168, 'C': .132, 'D': .1}.items():
    b.text(15.35, y, f'{k} {line[k][-1]:.2f}', color={'F': '#9A6A00', 'B': '#4F7FB8'}.get(k, COLOR[k]), va='center', size=12)
b.set_yscale('log')
b.yaxis.set_major_locator(FixedLocator([.1, .2, .5, 1, 2, 4]))
b.yaxis.set_major_formatter(FixedFormatter(['0.1', '0.2', '0.5', '1', '2', '4']))
b.yaxis.set_minor_locator(NullLocator())
b.set(title='共通誤答数(二人とも間違えている問い)', ylabel='32問中(対数の目盛り)', xlabel='6手目から最後までの経過', ylim=(.085, 5), xlim=(-.4, 18))
b.set_xticks([1.5, 9.5, 15], ['途中1', '途中2', '最後'])

rng = random.Random(1)
c.axhline(0, color='#3A3A3A', lw=1.2, zorder=1)
for i, k in enumerate('BCDEF'):
    v = [x - y for x, y in zip(pairs[k], pairs['A'])]
    c.scatter([i + rng.uniform(-.27, .27) for _ in v], v, s=5, color=COLOR[k], alpha=.45, lw=0, zorder=2)
    c.plot([i - .33, i + .33], [median(v)] * 2, color='black', lw=2.2, zorder=3)
    c.text(i, 6.9, f'改善{sum(x < 0 for x in v)}\n悪化{sum(x > 0 for x in v)}', ha='center', va='bottom')
c.set(title='400組それぞれの、Aとの差', ylabel='ポイント(下ほど改善)', ylim=(-9.8, 9.6), xlim=(-.5, 4.5), yticks=(-8, -4, 0, 4))
c.set_xticks(range(5), list('BCDEF'))
for q in (a, b, c):
    q.tick_params(axis='x', length=0)
    q.grid(axis='y', color='#E6E6E6', lw=.7)
    q.set_axisbelow(True)
fig.savefig(HERE / 'natural.png')
