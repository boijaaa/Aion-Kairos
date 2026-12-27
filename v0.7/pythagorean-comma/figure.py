"""Draw comma.png from results/checks.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, PALE, GREY = '#C4391D', '#2A5CAA', '#C9C4BB', '#6B6B6B'
wrong = {}
with (HERE / 'results' / 'checks.csv').open(encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        if (r['setting'], r['shared'], r['how_the_place_is_chosen']) == ('480 circuits, one question each', 'answers', 'disagreement'):
            wrong[r['regrouping'], int(r['checks'])] = float(r['wrong'])

fig, ax = plt.subplots(3, 1, figsize=(4.56, 10.9), layout='constrained', gridspec_kw=dict(height_ratios=[1.12, 1, 1]))
fig.get_layout_engine().set(h_pad=.09)
a, pos = ax[0], {}
for i, row in enumerate(('GHI', 'ABC', 'JKL', 'DEF')):
    a.add_patch(FancyBboxPatch((-.42, -i - .27), 2.84, .54, boxstyle='round,pad=0.02,rounding_size=.2', fc='#EFECE6', ec='none', zorder=0))
    pos.update({c: (j, -i) for j, c in enumerate(row)})
for p, q in ('AH', 'BI', 'CJ', 'DK', 'EL'):
    a.plot(*zip(pos[p], pos[q]), color=RED, lw=2.6, zorder=1, solid_capstyle='round')
for c, (x, y) in pos.items():
    alone = c in 'FG'
    a.scatter([x], [y], s=430, fc='white', ec=GREY if alone else RED, lw=1.8, ls='--' if alone else '-', zorder=2)
    a.text(x, y - .015, c, ha='center', va='center', size=13, zorder=3)
    if alone:
        a.text(2.62, y, c + 'は1人', va='center', size=12, color=GREY)
a.set(xlim=(-.55, 3.55), ylim=(-3.42, .42), title='mod 7 で組むと、4集団は1本の線になる')
a.axis('off')
b, t = ax[1], range(13)
column, seven = [wrong['mod 3', i] for i in t], [wrong['mod 7', i] for i in t]
b.axvline(7, color='#DAD6CE', lw=6, zorder=0)
b.plot(t, column, color=BLUE, ls='--', marker='s', ms=5, lw=2, zorder=3)
b.plot(t, seven, color=RED, marker='o', ms=5.5, lw=2.4, zorder=4)
for x, y, s, c, size in ((2.15, 7.3, 'mod 7', RED, 13), (.35, 1.85, '転置', BLUE, 13), (7.4, 10.3, '曲と同じ7回', GREY, 12), (7.4, 3.5, f'転置 {column[7]:.1f}', BLUE, 12), (7.4, 1.6, f'mod 7 {seven[7]:.1f}', RED, 12)):
    b.text(x, y, s, color=c, size=size)
b.set(title='はじめは転置が勝ち、あとで逆転する', xlabel='組み替えたあと、全員で確かめた回数', ylabel='1人の間違い(48問中)', ylim=(0, 12.6), xlim=(-.4, 12.4), xticks=range(0, 13, 2), yticks=(0, 3, 6, 9, 12))
c, after = ax[2], [wrong[f'mod {m}', 7] for m in range(1, 13)]
bars = c.bar(range(1, 13), after, color=[RED if m == 7 else BLUE if m == 3 else PALE for m in range(1, 13)], width=.72)
bars[2].set(hatch='//', edgecolor='white', linewidth=0)
c.text(3, after[2] + .04, '転置', ha='center', color=BLUE, size=12)
c.plot([7, 7], [after[6] + .02, 1.13], color=RED, lw=1)
c.text(7, 1.16, 'mod 7', ha='center', color=RED, size=12)
c.set(title='7回確かめたあと、何人おきがよかったか', xlabel='何人おきに組むか(1=全員、12=誰とも組まない)', ylabel='1人の間違い(48問中)', ylim=(0, 1.52), xlim=(.3, 12.7), xticks=range(1, 13), yticks=(0, .5, 1, 1.5))
c.tick_params(axis='x', length=0)
for q in (b, c):
    q.grid(axis='y', color='#E6E6E6', lw=.7)
    q.set_axisbelow(True)
fig.savefig(HERE / 'comma.png')
