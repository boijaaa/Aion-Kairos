"""Draw curves.png from results/. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY, PALE, INK = '#C4391D', '#2A5CAA', '#6B6B6B', '#C9C4BB', '#1A1A1A'


def table(name):
    with (HERE / 'results' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


K = {}
for r in table('curve'):
    if r['version'] == 'main' and r['target'] == 'all':
        K.setdefault((r['way'][0], r['proposals']), []).append(float(r['reached_pct']))
fig, c = plt.subplots(figsize=(4.56, 4))
c.axvspan(.4, 5.5, color='#F1EEE7', lw=0, zorder=0)
c.axvline(8, color='#A9A49A', lw=1, ls=(0, (2, 2)), zorder=1)
for way, col in (('4', '#8A6A12'), ('5', BLUE), ('2', INK), ('3', RED)):
    for kind in [''] if way == '2' else ['alike', 'scattered']:
        c.plot(range(1, 15), K[way, kind][:14], color=col, lw=2.6 if way == '3' else 1.9, ls=(0, (4, 1.6)) if kind == 'alike' else '-', marker='s' if way == '2' else None, ms=4.5)
for x, y, way, col in ((5.3, 55, '2', INK), (8.35, 43, '3', RED), (11.4, 43, '5', BLUE), (12.6, 16, '4', '#8A6A12')):
    c.text(x, y, way, color=col, size=13, fontweight='bold', ha='center', va='center')
c.text(2.95, 88, '3〜5は、ここまで\n案を見ている', ha='center', va='center', color=GREY)
c.set(xlim=(.4, 14.4), ylim=(-3, 106), xticks=[1, 3, 5, 8, 10, 12, 14], yticks=range(0, 101, 25), xlabel='見た本数の合計(案も数える)', ylabel='着いた割合(%)')
c.legend([plt.Line2D([], [], color=GREY, lw=2), plt.Line2D([], [], color=GREY, lw=2, ls=(0, (4, 1.6)))], ['ばらばら5本', '似た5本'], loc='lower right', bbox_to_anchor=(1, 1), ncols=2)
fig.savefig(HERE / 'curves.png')
