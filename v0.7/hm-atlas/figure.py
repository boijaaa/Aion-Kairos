"""Draw atlas.png from results/outcomes.csv. Needs matplotlib and a Japanese font."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': ['Noto Sans CJK JP', 'Yu Gothic', 'Hiragino Sans', 'IPAexGothic'], 'font.size': 11, 'axes.titlesize': 13, 'axes.titlelocation': 'left',
                     'axes.labelsize': 12, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
RED, PALE, BLUE, GREY = '#C4391D', '#C9C4BB', '#2A5CAA', '#6B6B6B'
with (HERE / 'results' / 'outcomes.csv').open(encoding='utf-8', newline='') as f:
    ROWS = {(r['setting'], r['sections']): r for r in csv.DictReader(f)}

fig, ax = plt.subplots(3, 1, figsize=(4.56, 10.2), layout='constrained')
for a, setting, title, top, ticks in ((ax[0], 'facts96_all_hear', '12人全員に聞こえるとき', 5.4, (0, 2, 4)), (ax[1], 'facts96_unit_hears', 'その組にだけ聞こえるとき', 28, (0, 10, 20))):
    v = [float(ROWS[setting, p]['wrong_after_3']) for p in ('CRR', 'RCR', 'RRC', 'RRR')]
    best = v.index(min(v))
    a.bar(range(4), v, color=[RED if i == best else PALE for i in range(4)], width=.66)
    for i, x in enumerate(v):
        a.text(i, x + top * .02, f'{x:.1f}', ha='center', color=RED if i == best else 'black', size=12)
    a.set(title=title, xlabel='縦に読む節をどこに置くか', ylabel='1人の間違い(96個のうち)', ylim=(0, top), yticks=ticks)
    a.set_xticks(range(4), ['最初', '真ん中', '最後(曲)', 'なし'])
c = ax[2]
for i, p in enumerate(('RRR', 'RRC', 'RRD')):
    found, spread = (float(ROWS['circuits48_unit_hears', p][k]) for k in ('found_pct', 'spread_to_all_three_pct'))
    c.bar(i - .19, found, .36, color=PALE)
    c.bar(i + .19, spread, .36, color=BLUE, hatch='//', edgecolor='white', linewidth=0)
    c.text(i - .18, found + 2, f'{found:.0f}', ha='center', size=12)
    c.text(i + .18, spread + 2, f'{spread:.0f}', ha='center', color=BLUE, size=12, bbox=dict(facecolor='white', edgecolor='none', pad=.6))
c.text(-.42, 118, '薄い棒: 見つけた', color=GREY, size=12)
c.text(1.05, 118, '斜線: 3人に広がった', color=BLUE, size=12)
c.set(title='最後の節で、集団の盲点はどうなったか', xlabel='最後の節の組み方', ylabel='%', ylim=(0, 131), yticks=(0, 50, 100))
c.set_xticks(range(3), ['横のまま', '縦', '混ぜる'])
for a in ax:
    a.grid(axis='y', color='#E6E6E6', lw=.7)
    a.set_axisbelow(True)
    a.tick_params(axis='x', length=0)
fig.savefig(HERE / 'atlas.png')
