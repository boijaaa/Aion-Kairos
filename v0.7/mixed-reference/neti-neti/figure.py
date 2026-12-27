"""Draw reasons.png from results/curve.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, BLUE, GREY = '#C4391D', '#2A5CAA', '#6B6B6B'
K = {}
with (HERE / 'results' / 'curve.csv').open(encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        K.setdefault((r['reasons_for_proposals'], r['reasons_for_found'], r['proposals']), []).append(float(r['reached_pct']))
fig, a = plt.subplots(figsize=(4.56, 4.6), layout='constrained')
x = range(1, 31)
for way, colour, dash, width in ((('no proposals', 'yes', ''), GREY, '-', 1.6), (('yes', 'yes', 'scattered'), BLUE, '-', 1.9), (('yes', 'no', 'scattered'), RED, '-', 2.6), (('yes', 'no', 'alike'), RED, (0, (4, 1.6)), 2.0),
                                 (('no proposals', 'no', ''), GREY, (0, (1.5, 1.5)), 1.9)):
    a.plot(x, K[way][:30], color=colour, ls=dash, lw=width)
a.set(title='どこに理由を言えるかで、案の値打ちが変わる', xlabel='見た本数(案も1本と数える)', ylabel='正解に着いた割合(%)', xlim=(0, 31), ylim=(0, 113), xticks=(1, 5, 10, 15, 20, 25, 30), yticks=range(0, 101, 20))
for px, py, text, colour, side in ((5.0, 103, '案なし・理由あり', GREY, 'center'), (10.6, 90.5, 'どちらにも理由', BLUE, 'left'), (17.0, 53, '案にだけ理由\n実線: ばらばら\n破線: 似た案', RED, 'left'),
                                   (17.0, 24, '案なし・理由なし', GREY, 'left')):
    a.text(px, py, text, color=colour, ha=side, va='center', linespacing=1.3, bbox=dict(facecolor='white', edgecolor='none', pad=.8), zorder=1)
a.grid(axis='y', color='#E6E6E6', lw=.7)
a.set_axisbelow(True)
fig.savefig(HERE / 'reasons.png')
